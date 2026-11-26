"""What a waiver move is worth, and when to make it: a small decision table.

A point this week is not worth a point in Week 16. This week's matchup can swing the
playoff race (Week 12 of 2026: playoffs 58% with a win, 9% with a loss), so each move is
scored on the owner's goals (config.json "goals"): playoff odds, title odds and the odds
of not finishing last, weighted, week by week.

- Regular-season week w: change in win chance = points gained × the win-probability
  slope at that week's projected margin (normal approximation: slope = φ(z)/σ with
  z = Φ⁻¹(win chance) and σ from this week's simulated score spread); then × the gaps in
  playoff, title and last-place odds between winning and losing that week (league_sim swing).
- Playoff week: either bracket (league_sim playoff_swing). In the championship bracket a
  win moves my title odds; in the toilet bowl the loser advances and the loser of its final
  is last, so a point there lowers my last-place odds. Each is weighted by how often I play
  that week. Without the simulation's playoff swing: title chance × slope at an even game ÷ ½.
- Options: claim now; wait for the first run after the dropped player's game (when the
  move costs this week and he wouldn't start this week), which keeps this week's points
  but loses him if another team claims him first; or skip. The chance he's claimed first
  comes from this league's claims a run at his position this season (waivers.claim_rates)
  × his share of the position's waiver interest (Sleeper trending adds among the targets),
  over the runs before the wait run. The best option by goal value is the advice.

Stdlib only. Display and advice: nothing here changes a projection.
"""
from __future__ import annotations

import math
from datetime import datetime

Z90 = 1.2816                 # 10th-90th percentile half-width in SDs
HOT_ADDS = 100_000           # bid_value.HOT_ADDS: trending adds that make a bidding war likely


def _phi(z: float) -> float:
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def _inv_norm(p: float) -> float:
    """Φ⁻¹ by bisection (stdlib; p clipped to [0.001, 0.999])."""
    p = min(max(p, 0.001), 0.999)
    lo, hi = -6.0, 6.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if 0.5 * (1 + math.erf(mid / math.sqrt(2))) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def margin_sd(matchup: dict | None) -> float:
    """SD of (my score − theirs) from this week's simulated 10th/90th percentiles."""
    m = matchup or {}
    try:
        a = (m["my_p90"] - m["my_p10"]) / (2 * Z90)
        b = (m["their_p90"] - m["their_p10"]) / (2 * Z90)
        sd = math.sqrt(a * a + b * b)
        return sd if sd > 1 else 35.0
    except (KeyError, TypeError):
        return 35.0


def slope(win_prob: float, sd: float) -> float:
    """Change in win chance per projected point at this win chance."""
    return _phi(_inv_norm(win_prob)) / sd


GOALS = {"playoffs": 1.0, "title": 1.0, "avoid_last": 0.5}   # config.json "goals" overrides


def goals(board: dict) -> dict:
    g = dict(GOALS)
    g.update({k: float(v) for k, v in (board.get("goals") or {}).items() if k in GOALS})
    return g


def week_values(board: dict) -> dict:
    """{week: per projected point: "win" (Δ win chance), "title", "playoff", "last" (Δ chance of
    NOT finishing last) and "utility" (the owner's goals: playoffs, title, avoid last, weighted)}."""
    lo = board.get("league_odds") or {}
    m = board.get("matchup") or {}
    g = goals(board)
    sd = margin_sd(m)
    me = next((t for t in lo.get("teams") or [] if t.get("me")), {}) or {}
    title = me.get("title_prob") or 0.0
    out = {}
    for s in lo.get("swing") or []:
        wp = s.get("win_prob")
        if s.get("week") == board.get("week") and m.get("win_prob") is not None:
            wp = m["win_prob"]
        if wp is None or s.get("playoff_if_win") is None:
            continue
        k = slope(wp, sd)
        v = {"win": k,
             "title": k * ((s.get("title_if_win") or 0) - (s.get("title_if_lose") or 0)),
             "playoff": k * (s["playoff_if_win"] - s["playoff_if_lose"]),
             "last": k * ((s.get("last_if_lose") or 0) - (s.get("last_if_win") or 0))}
        v["utility"] = g["playoffs"] * v["playoff"] + g["title"] * v["title"] + g["avoid_last"] * v["last"]
        out[s["week"]] = v
    # Playoff weeks: either bracket. In the championship bracket a win moves my title odds; in
    # the toilet bowl a loss moves me toward last (league_sim playoff_swing).
    for s in lo.get("playoff_swing") or []:
        if s.get("p_play") is None or s.get("win_prob") is None:
            continue
        k = slope(s["win_prob"], sd) * s["p_play"]
        v = {"win": k,
             "title": k * ((s.get("title_if_win") or 0) - (s.get("title_if_lose") or 0)),
             "playoff": 0.0,
             "last": k * ((s.get("last_if_lose") or 0) - (s.get("last_if_win") or 0))}
        v["utility"] = g["title"] * v["title"] + g["avoid_last"] * v["last"]
        out[s["week"]] = v
    k0 = slope(0.5, sd)
    for w in range(lo.get("playoff_week_start") or 15, (lo.get("playoff_week_start") or 15) + 3):
        t = title * k0 / 0.5
        out.setdefault(w, {"win": k0, "title": t, "playoff": 0.0, "last": 0.0, "utility": g["title"] * t})
    return out


def weekly_gains(step: dict, week: int) -> dict[int, float]:
    """Projected lineup points the move adds each week (bid_value's weeks; else this week only)."""
    imp = step.get("importance") or {}
    g = {int(x["week"]): float(x.get("gain") or 0.0) for x in imp.get("weeks") or [] if x.get("week") is not None}
    if not g and step.get("gain_week") is not None:
        g = {week: float(step["gain_week"])}
    return g


def first_run_after(runs_utc: list[str], t: datetime | None) -> str | None:
    for r in runs_utc or []:
        try:
            when = datetime.fromisoformat(r.replace("Z", "+00:00"))
        except ValueError:
            continue
        if t is None or when > t:
            return r
    return None


def runs_between(runs_utc: list[str], now: datetime, until: str | None) -> int:
    """Waiver runs after now and before `until` (where someone else could claim him first)."""
    n = 0
    for r in runs_utc or []:
        if until is not None and r >= until:
            break
        try:
            if datetime.fromisoformat(r.replace("Z", "+00:00")) > now:
                n += 1
        except ValueError:
            continue
    return n


def claim_risk(board: dict, step: dict, runs: int) -> float | None:
    """Chance another team claims him over `runs` daily runs: this league's claims a run at his
    position this season (waivers.claim_rates) × his share of the position's waiver interest
    (Sleeper trending adds among this week's targets at the position; else by rank)."""
    w = board.get("waivers") or {}
    pos = (step.get("add") or {}).get("pos")
    rate = (w.get("claim_rates") or {}).get(pos)
    if rate is None or runs <= 0:
        return None if rate is None else 0.0
    pool = [t for t in w.get("targets") or [] if t.get("pos") == pos]
    me = (step.get("add") or {}).get("id")
    if not any(t.get("player_id") == me for t in pool):
        share = 1.0 / max(len(pool) + 1, 1)
    else:
        weights = [max(t.get("trending_adds") or 0, 5000) for t in pool]
        if not any(t.get("trending_adds") for t in pool):
            weights = [1.0 / (i + 1) for i in range(len(pool))]
        share = weights[[t.get("player_id") for t in pool].index(me)] / sum(weights)
    per_run = min(rate * share, 0.95)
    return round(1 - (1 - per_run) ** runs, 3)


def weigh(step: dict, board: dict, wv: dict, drop_kickoff: datetime | None, now: datetime,
          trending: int | None = None, sast=None) -> dict:
    """The move as a decision: claim now, wait for the run after the drop's game, or skip, each
    scored on the owner's goals (title, playoffs, not finishing last) week by week."""
    week = board.get("week")
    gains = weekly_gains(step, week)
    now_g = gains.get(week, 0.0)
    v_now = wv.get(week) or {}
    later = {w: g for w, g in gains.items() if w != week}
    agg = lambda key, gs: sum(g * (wv.get(w) or {}).get(key, 0.0) for w, g in gs.items())  # noqa: E731
    out = {"pts_now": round(now_g, 2), "pts_later": round(sum(later.values()), 2),
           "win_now": round(now_g * v_now.get("win", 0.0), 4), "goals": goals(board),
           "when": "now", "run_utc": None}
    for key in ("title", "playoff", "last", "utility"):
        out[f"{key}_now"] = round(now_g * v_now.get(key, 0.0), 5)
        out[f"{key}_later"] = round(agg(key, later), 5)
    out["title_total"] = round(out["title_now"] + out["title_later"], 5)
    u_now, u_later = out["utility_now"], out["utility_later"]
    starts_now = any(x.get("starts") and int(x.get("week", -1)) == week
                     for x in (step.get("importance") or {}).get("weeks") or [])
    # Options. Waiting is open only when the move costs this week, he wouldn't start this week,
    # and the drop still has a game to play: the first run after it keeps this week's points.
    runs = (board.get("waivers") or {}).get("timing", {}).get("runs_utc")
    run = None
    if now_g < 0 and not starts_now and step.get("kind") != "now" and drop_kickoff and drop_kickoff > now:
        run = first_run_after(runs, drop_kickoff)
    options = [{"option": "claim now", "utility": round(u_now + u_later, 5)}, {"option": "skip", "utility": 0.0}]
    if run:
        p = claim_risk(board, step, runs_between(runs, now, run))
        if p is None:
            p = 0.25 if (trending or 0) < HOT_ADDS else 0.6     # no league history: a cautious guess
        out["p_taken"] = p
        out["breakeven_risk"] = round(-u_now / u_later, 3) if u_later > 0 else None
        options.insert(1, {"option": "wait", "utility": round((1 - p) * u_later, 5), "run_utc": run,
                           "run_sast": sast(datetime.fromisoformat(run.replace("Z", "+00:00"))) if sast else run})
    best = max(options, key=lambda o: o["utility"])
    out["options"] = options
    out["verdict"] = "not worth it" if best["option"] == "skip" else "worth it"
    if best["option"] == "wait":
        out.update(when="after_drop_plays", run_utc=best["run_utc"], run_sast=best["run_sast"])
    return out


def _poss(name: str) -> str:
    return name + ("'" if name.endswith("s") else "'s")


def text(st: dict, step: dict) -> str:
    """One line for Your moves: the numbers, then the decision."""
    add = (step.get("add") or {}).get("name") or "him"
    drop = (step.get("drop") or {}).get("name")
    pct = lambda x: f"{100 * x:+.1f}%"  # noqa: E731
    head = (f"This week {st['pts_now']:+.1f} pts ({pct(st['win_now'])} to win, {pct(st['playoff_now'])} playoffs, "
            f"{pct(st['last_now'])} to avoid last); later weeks {st['pts_later']:+.1f} pts "
            f"({pct(st['playoff_later'])} playoffs, {pct(st['title_later'])} title, {pct(st['last_later'])} to avoid last).")
    p = st.get("p_taken")
    if st.get("when") == "after_drop_plays":
        return (head + f" Wait: claim {add} at the {st.get('run_sast')} run, after {_poss(drop)} game. The chance "
                f"someone claims him first is about {round(100 * p)}%, under the {round(100 * st['breakeven_risk'])}% "
                f"that would make claiming now better.")
    if st.get("verdict") == "not worth it":
        return head + " Not worth it: this week matters more than what he adds later."
    if p is not None and st.get("breakeven_risk") is not None:
        return (head + f" Claim now: the chance someone takes him before {_poss(drop)} game is about "
                f"{round(100 * p)}%, above the {round(100 * st['breakeven_risk'])}% break-even.")
    return head + " Worth it now."


def weigh_plan(board: dict, players: list[dict], now: datetime, trending: dict | None = None, sast=None) -> None:
    """Annotates board.waivers.plan steps with their stakes and timing (in place)."""
    plan = ((board.get("waivers") or {}).get("plan") or {})
    steps = plan.get("steps") or []
    if not steps or not board.get("league_odds"):
        return
    wv = week_values(board)
    by_id = {p["id"]: p for p in players}
    for s in steps:
        d = by_id.get((s.get("drop") or {}).get("id")) or {}
        ko = None
        if d.get("kickoff_utc") and not d.get("bye"):
            try:
                ko = datetime.fromisoformat(d["kickoff_utc"].replace("Z", "+00:00"))
            except ValueError:
                ko = None
        st = weigh(s, board, wv, ko, now, (trending or {}).get((s.get("add") or {}).get("id")), sast)
        st["text"] = text(st, s)
        s["stakes"] = st
