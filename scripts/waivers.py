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


def week_lock(ctx: Ctx, now: datetime) -> datetime | None:
    """Kickoff of the last game of the latest week whose games have all kicked off:
    from then until the next waiver run, nobody can be added without a claim."""
    by_week = defaultdict(list)
    for (t, w), g in ctx.cur.games.items():
        if g.get("kickoff"):
            by_week[w].append(g["kickoff"])
    done = [max(k) for w, k in by_week.items() if max(k) <= now]
    return max(done) if done else None


def availability(ctx: Ctx, team: str | None, pid: str, tx: list[dict], tm: dict, now: datetime) -> dict:
    """Free agent now, or on waivers until the next run: a player locks to
    waivers once his game kicks off, and a dropped player waits a day."""
    last_run = datetime.fromisoformat(tm["last_run_utc"].replace("Z", "+00:00")) if tm["last_run_utc"] else None
    reason = None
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
# ---------------------------------------------------------------------------
# Claim plan: the week's moves as Sleeper claims (rule 8)
# ---------------------------------------------------------------------------
STREAM_CHAIN = 3            # stream claims stacked on the same drop
FA_EDGE = 0.5               # a free agent within this of the best claim this week is taken instead (certain, free)
PIVOT_SHARE_CAP = 0.4       # a rest-of-season K/DEF bid never uses more than this share of FAAB left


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
               replace_ros: float | None = None) -> dict | None:
    """K/DEF moves as Sleeper claims. Sleeper processes claims from the highest bid
    down; once a drop player is gone, the remaining claims with that drop fail.
      1. rest-of-season switch (advice "pivot"): drop the current one, bid to win a
         bidding war (this season's contested winners), capped at PIVOT_SHARE_CAP of FAAB;
      2. this week's stream (advice "stream"): up to STREAM_CHAIN claims stacked on one
         bench drop, bids descending so they're tried in order;
      3. if every stream claim fails: the best free agent, added after the run."""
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
    if pivot:
        # A rest-of-season switch is worth winning outright: bid over every contested
        # claim at this position this season, capped at PIVOT_SHARE_CAP of FAAB.
        want = (cont.get("max") or cont.get("p75") or 2 * uncont) + 1
        bid = int(max(1, min(want, PIVOT_SHARE_CAP * (faab if faab is not None else my_left), left)))
        steps.append({"kind": "claim" if pivot["availability"]["status"] != "free_agent" else "now",
                      "add": {"id": pivot["player_id"], "name": pivot["name"], "pos": pos, "team": pivot["team"]},
                      "drop": {"id": mine.get("id"), "name": mine.get("name"), "pos": pos},
                      "bid": bid if pivot["availability"]["status"] != "free_agent" else None,
                      "likely": uncont, "contested": cont.get("p75"),
                      "this_week": pivot["this_week"], "ros": pivot["ros"],
                      "gain_week": round((pivot["this_week"] or 0) - (mine.get("this_week") or 0), 1),
                      "gain_ros": round(pivot["ros"] - (mine.get("ros") or 0), 2), "fallback_of": None,
                      "why": f"Rest of season {pivot['ros']:.1f} a week vs {mine.get('ros', 0):.1f} for {mine.get('name')}"
                             f" (playoffs {pivot['playoff_avg']} vs {mine.get('playoff_avg')}). The bid beats every contested {pos} "
                             f"claim this season (those went for ${cont.get('median')}–${cont.get('max')}; "
                             f"uncontested ones ${uncont}).",
                      "if": None})
        left -= bid if steps[-1]["bid"] else 0
    # A one-week stream may only drop a bench player worth no more than what's still
    # on waivers (replace_ros): never a real contributor for one week of K/DEF.
    stream_drop = next((d for d in drops if d["player_id"] not in used_drops
                        and (replace_ros is None or d["ros"] <= replace_ros)), None)
    streams = [c for c in kd.get("stream", []) if c["availability"]["status"] != "free_agent"
               and (not pivot or c["player_id"] != pivot["player_id"])]
    base_week = max((pivot or {}).get("this_week") or 0, mine.get("this_week") or 0)
    alternatives = []
    fa = next((c for c in free_now if c["availability"]["status"] == "free_agent"
               and (not pivot or c["player_id"] != pivot["player_id"])), None)
    best_claim = max((c["this_week"] or 0 for c in streams), default=0)
    if st and stream_drop and fa and fa["this_week"] and fa["this_week"] > base_week \
            and fa["this_week"] >= best_claim - FA_EDGE:
        # A free agent nearly as good as the best claim: take him now (no bid, no
        # bidding war); the claim stack becomes the alternative.
        steps.append({"kind": "now", "add": {"id": fa["player_id"], "name": fa["name"], "pos": pos, "team": fa["team"]},
                      "drop": {"id": stream_drop["player_id"], "name": stream_drop["name"], "pos": stream_drop["pos"]},
                      "bid": None, "likely": None, "contested": None, "this_week": fa["this_week"], "ros": fa["ros"],
                      "gain_week": round(fa["this_week"] - (mine.get("this_week") or 0), 1), "gain_ros": None,
                      "fallback_of": None,
                      "why": f"Free agent now: no bid, no bidding war. This week {fa['this_week']} vs {fa['opp']} "
                             f"(best claim {best_claim}); rest of season {fa['ros']:.1f} a week, playoffs {fa['playoff_avg']}"
                             + (f", so with {pivot['name']} you can start the better of the two each week" if pivot else ""),
                      "if": None})
        used_drops.add(stream_drop["player_id"])
        alternatives = [{"add": c["name"], "drop": stream_drop["name"], "bid": max(1, int(min(uncont + 2, left)) - i),
                         "this_week": c["this_week"], "ros": c["ros"]} for i, c in enumerate(streams[:STREAM_CHAIN])]
        streams = []
    if st and stream_drop and streams:
        first = len(steps) + 1
        bid0 = int(max(1, min(uncont + 2, left - STREAM_CHAIN)))
        for i, c in enumerate(streams[:STREAM_CHAIN]):
            gw = round((c["this_week"] or 0) - base_week, 1)
            if gw <= 0:
                break
            bid = max(1, bid0 - i)
            steps.append({"kind": "claim", "add": {"id": c["player_id"], "name": c["name"], "pos": pos, "team": c["team"]},
                          "drop": {"id": stream_drop["player_id"], "name": stream_drop["name"], "pos": stream_drop["pos"]},
                          "bid": bid, "likely": uncont, "contested": cont.get("p75"),
                          "this_week": c["this_week"], "ros": c["ros"],
                          "gain_week": round((c["this_week"] or 0) - (mine.get("this_week") or 0), 1),
                          "gain_ros": None, "fallback_of": None if i == 0 else first + i - 1,
                          "why": f"This week {c['this_week']} vs {c['opp']}"
                                 + (f": {gw:+.1f} over {pivot['name']} if that claim wins" if pivot else ""),
                          "if": None if i == 0 else "Only if the claims above it with the same drop fail"})
        if fa and fa["this_week"] and fa["this_week"] > (mine.get("this_week") or 0):
            steps.append({"kind": "now", "add": {"id": fa["player_id"], "name": fa["name"], "pos": pos, "team": fa["team"]},
                          "drop": {"id": stream_drop["player_id"], "name": stream_drop["name"], "pos": stream_drop["pos"]},
                          "bid": None, "likely": None, "contested": None, "this_week": fa["this_week"], "ros": fa["ros"],
                          "gain_week": round(fa["this_week"] - (mine.get("this_week") or 0), 1), "gain_ros": None,
                          "fallback_of": first,
                          "why": f"Free agent: no bid, no waiting. This week {fa['this_week']} vs {fa['opp']}; "
                                 f"rest of season {fa['ros']:.1f}.",
                          "if": f"If no stream claim wins, add him after the run ({run_sast}) before his game"})
        used_drops.add(stream_drop["player_id"])
    for i, x in enumerate(steps, 1):
        x["order"] = i
    return {"steps": steps, "alternatives": alternatives}


def build_plan(out: dict, drops: list[dict], skill_rows: list[dict], market: dict) -> dict:
    """Every suggested move in one list: the best RB/WR/TE target (own drop), then
    the DEF and K moves. Bids never add up to more than the FAAB left."""
    my_left = out["faab_left"]
    steps, used = [], set()
    top = next((r for r in skill_rows if r["gain"] >= 1.0 and not r.get("stash")), None)
    if top:
        b = top["bid"]["suggested"] if top["availability"]["status"] != "free_agent" else None
        steps.append({"kind": "claim" if b is not None else "now",
                      "add": {"id": top["player_id"], "name": top["name"], "pos": top["pos"], "team": top["team"]},
                      "drop": {"id": top["drop"]["player_id"], "name": top["drop"]["name"], "pos": None},
                      "bid": b, "likely": top["bid"]["likely"], "contested": None,
                      "this_week": top["this_week"], "ros": top["ros"], "gain_week": None, "gain_ros": top["gain"],
                      "fallback_of": None, "why": f"{top['gain']:+.1f} points a week for the rest of the season over "
                                                  f"{top['drop']['name']}", "if": None})
        used.add(top["drop"]["player_id"])
    outcomes, alternatives = [], []
    for pos, key in (("DEF", "defense"), ("K", "kicker")):
        kd = out.get(key) or {}
        p = claim_plan(kd, pos, market.get(pos, {}), my_left - sum(s_["bid"] or 0 for s_ in steps),
                       drops, used, kd.get("stream", []), out["timing"].get("next_run_sast"), faab=my_left,
                       replace_ros=max((r["ros"] for r in skill_rows if r is not top), default=None))
        if not p:
            continue
        steps.extend(p["steps"])
        alternatives += [{**x, "pos": pos} for x in p.get("alternatives", [])]
        if pos == "DEF":
            outcomes = def_outcomes(kd, p["steps"])
    for i, x in enumerate(steps, 1):
        x["order"] = i
        x["add"]["news_url"] = "https://news.google.com/search?q=" + x["add"]["name"].replace(" ", "+") + "+NFL"
    # Re-point fallbacks after renumbering (they referred to positions within their block).
    for x in steps:
        if x["fallback_of"] is not None:
            same = [y for y in steps if y["drop"]["id"] == x["drop"]["id"] and y["order"] < x["order"]]
            x["fallback_of"] = same[-1]["order"] if same else None
    spend = sum(x["bid"] or 0 for x in steps if x["fallback_of"] is None)
    return {"run_sast": out["timing"].get("next_run_sast"), "faab_left": my_left, "spend": spend,
            "left_after": round(my_left - spend), "steps": steps, "outcomes": outcomes,
            "alternatives": alternatives,
            "notes": ["Sleeper processes claims from the highest bid down; once a drop player is gone, the remaining "
                      "claims with that drop fail, so stacked claims are tried in order.",
                      "Spend counts the first claim of each stack (at most one per stack can win)."]}


def def_outcomes(kd: dict, steps: list[dict]) -> list[dict]:
    """Which defense starts this week in each way the DEF claims can go."""
    mine = kd.get("mine") or {}
    piv = next((s_ for s_ in steps if s_["drop"]["id"] == mine.get("id") and s_["kind"] == "claim"), None)
    sure = [s_ for s_ in steps if s_ is not piv and s_["kind"] == "now" and s_["fallback_of"] is None]
    stream = [s_ for s_ in steps if s_ is not piv and s_ not in sure and s_["fallback_of"] is None]
    out = []
    for piv_won in ([True, False] if piv else [False]):
        for st in (stream[:1] + [None]) if stream else [None]:
            held = [(piv["add"]["name"], piv["this_week"])] if (piv and piv_won) else [(mine.get("name"), mine.get("this_week") or 0)]
            held += [(x["add"]["name"], x["this_week"]) for x in sure]
            if st:
                held.append((st["add"]["name"], st["this_week"]))
            start = max(held, key=lambda h: h[1] or 0)
            cond = [f"{piv['add']['name']} {'wins' if piv_won else 'fails'}"] if piv else []
            if stream:
                cond.append(f"{st['add']['name']} wins" if st else "no stream claim wins")
            out.append({"if": ", ".join(cond) or "as planned",
                        "roster": " + ".join(h[0] for h in held), "start_def": start[0], "week_pts": start[1]})
    return out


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
                k = scale(m["base"], m.get("mean", m["healthy"]))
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

    # Hold, don't drop, a player whose team starts a new QB this week: wait a game to
    # see what the change does to his role (Warren, Week 12 of 2026: Richardson in).
    # "New" = his first start for the team in the last six games; a QB with a start
    # already (Milton, PHI) is judged on the games he's played with him.
    held = [{"player_id": p["id"], "name": p["name"], "pos": p["pos"],
             "why": f"{p['team']} starts a new QB ({(p.get('qb') or {}).get('starter')}) this week: wait a game to see"}
            for p in my_skill if (p.get("qb") or {}).get("new_qb") and not (p.get("qb") or {}).get("starts")]
    held_ids = {h["player_id"] for h in held}
    drops = sorted([p for p in my_skill if can_drop(p) and p["id"] not in held_ids], key=lambda p: p["ros"]["value"])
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
            k = scale(m["base"], m.get("mean", m["healthy"]))
            this = {**(this or {}), "exp_pts": m["value"]}
        ros = ctx.skill_ros(prof, wk, k)
        ros, rnote = returns_adjust(ret, prof, ros, k, player_name(pid, sp), wk)
        if own:
            if (ros.get("p_back") or {}).get(PLAYOFF_WEEKS[0], 0.0) < STASH_MIN_PLAYOFF:
                continue
            this = {**(this or {}), "exp_pts": (this or {}).get("exp_pts", 0.0) * ros["p_back"].get(wk, 0.0)}
        usage = ctx.skill_ros(prof, wk, 1.0)["value"] if k != 1.0 else ros["value"]
        targets.append((pid, sp, prof, ros, this, rnote, bool(own), m, usage))

    rows, demoted = [], []
    second = []
    for pid, sp, prof, ros, this, rnote, stash, m, usage in targets:
        drop = next((p for p in drops if p["ros"]["value"] < ros["value"]), None)
        gain = ros["value"] - drop["ros"]["value"] if drop else 0.0
        if (drop is None or gain < MIN_GAIN) and drops and not stash \
                and usage - drops[0]["ros"]["value"] >= MIN_GAIN:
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
                           "drop": drops[0]["name"], "usage_gain": round(usage - drops[0]["ros"]["value"], 1),
                           "returned": bool(back), "trending_adds": inp.signals.get("trending", {}).get(pid),
                           "availability": availability(ctx, prof["team"], pid, tx, tm, now),
                           "bid": bids.suggest(prof["pos"], volume_value(ctx, ctx.cur, sp, prof["pos"], wk),
                                               usage - drops[0]["ros"]["value"], my_left, avg_left_now, lefts),
                           "note": ("Back from injury in his last game. " if back else "")
                                   + f"Our usage model: {usage:.1f} a week; blended with the other factors "
                                     f"(Sleeper {m['sleeper'] if m and m.get('sleeper') is not None else '–'}): {ros['value']:.1f}."})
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
            "sleeper_pts": None if not (m and m.get("sleeper") is not None) else round(m["sleeper"], 1),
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
                k = scale(m["base"], m.get("mean", m["healthy"]))
                this = m["value"]
                weekly = {w: (None if v is None else v * k) for w, v in ros["weekly"].items()}
                ros = {**ctx.ros(weekly), "weekly": weekly}
            cands.append({"player_id": pid, "name": player_name(pid, sp), "team": team,
                          "this_week": this and round(this, 1), "ros": ros["value"],
                          "sleeper_pts": None if not (m and m.get("sleeper") is not None) else round(m["sleeper"], 1),
                          "playoff_avg": ros["playoff_avg"], "bye": ros["byes"][0] if ros["byes"] else None,
                          "opp": (ctx.cur.games.get((team, wk)) or {}).get("opp"),
                          "availability": availability(ctx, team, pid, tx, tm, now)})
        my_this = (mine_p or {}).get("exp_pts") or 0.0
        my_ros = ((mine_p or {}).get("ros") or {}).get("value") or 0.0
        stream = sorted([c for c in cands if c["this_week"] is not None], key=lambda c: -c["this_week"])[:5]
        pivot = sorted(cands, key=lambda c: -c["ros"])[:5]
        out = {"mine": mine_p and {"id": mine_p["id"], "name": mine_p["name"], "this_week": my_this, "ros": my_ros,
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

    out = {
        "timing": tm,
        "faab_left": my_left, "budget": budget, "avg_faab_left": round(avg_left_now, 1),
        "league": league,
        "targets": rows[:10],
        # Targets on the old rest-of-season value that a returning first choice
        # (scripts/returns.py) takes off the list, with the reason.
        "returns_demoted": sorted(demoted, key=lambda r: -r["ros_before_returns"])[:5],
        "drop_candidates": drop_rows,
        "held": held,
        "second_look": sorted(second, key=lambda r: -r["usage_gain"])[:12],
        "kicker": kdef_block("K"),
        "defense": kdef_block("DEF"),
        "bid_model": {"claims": bids.n, "seasons": sorted({r["season"] for r in bids.rows}),
                      "note": "Winning bids since 2023, as a share of the league's average FAAB left at the time; "
                              "nearest claims by role value at the same position, this season weighted most."},
    }
    try:
        market = {pos: kdef_market(tx, pos, sps) for pos in ("DEF", "K")}
        out["kdef_market"] = market
        out["plan"] = build_plan(out, drop_rows, rows, market)
    except Exception as e:  # noqa: BLE001  (the plan is a summary; the lists stand without it)
        out["plan"] = {"error": f"{type(e).__name__}: {e}", "steps": []}
    return out
