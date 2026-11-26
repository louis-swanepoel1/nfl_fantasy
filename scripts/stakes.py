"""What a waiver move is worth in title and playoff odds, and when to make it.

A point this week is not worth a point in Week 16. This week's matchup can swing the
playoff race (Week 12 of 2026: playoffs 58% with a win, 9% with a loss), so a move that
costs a point now is weighed against the points it adds later, all in the same unit:
the change in my title odds (and playoff odds for the regular-season weeks).

- Regular-season week w: change in win chance = points gained × the win-probability
  slope at that week's projected margin (normal approximation: slope = φ(z)/σ with
  z = Φ⁻¹(win chance) and σ from this week's simulated score spread); then × the gap in
  title (and playoff) odds between winning and losing that week (league_sim's swing).
- Playoff week: a knockout game, so a point moves my title odds by about
  title chance × slope at an even game ÷ ½.
- Timing: with daily waivers, a claim that drops a player who still plays this week can
  wait for the first run after his game (Week 12: Wednesday's run, before Week 13's
  games). Waiting keeps this week's points and loses only if someone else claims the
  target first. The board says how likely that would have to be before claiming now is
  the better call (break-even risk = cost now ÷ gain later), and claims now when the
  target is in demand (Sleeper trending adds) or he starts this week.

Stdlib only. Display and advice: nothing here changes a projection.
"""
from __future__ import annotations

import math
from datetime import datetime

Z90 = 1.2816                 # 10th-90th percentile half-width in SDs
DEFER_MIN_RISK = 0.15        # wait only if claiming now costs 15%+ of what he adds later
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


def week_values(board: dict) -> dict:
    """{week: {"title": Δtitle per point, "playoff": Δplayoff per point, "win": Δwin per point}}."""
    lo = board.get("league_odds") or {}
    m = board.get("matchup") or {}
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
        out[s["week"]] = {"win": k,
                          "title": k * ((s.get("title_if_win") or 0) - (s.get("title_if_lose") or 0)),
                          "playoff": k * (s["playoff_if_win"] - s["playoff_if_lose"])}
    k0 = slope(0.5, sd)
    for w in range(lo.get("playoff_week_start") or 15, (lo.get("playoff_week_start") or 15) + 3):
        out.setdefault(w, {"win": k0, "title": title * k0 / 0.5, "playoff": 0.0})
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


def weigh(step: dict, board: dict, wv: dict, drop_kickoff: datetime | None, now: datetime,
          trending: int | None = None, sast=None) -> dict:
    """The move's value in title/playoff odds, this week vs later, and when to claim."""
    week = board.get("week")
    gains = weekly_gains(step, week)
    now_g = gains.get(week, 0.0)
    v_now = wv.get(week) or {}
    later = {w: g for w, g in gains.items() if w != week}
    title_now = now_g * v_now.get("title", 0.0)
    playoff_now = now_g * v_now.get("playoff", 0.0)
    title_later = sum(g * (wv.get(w) or {}).get("title", 0.0) for w, g in later.items())
    playoff_later = sum(g * (wv.get(w) or {}).get("playoff", 0.0) for w, g in later.items())
    out = {"pts_now": round(now_g, 2), "pts_later": round(sum(later.values()), 2),
           "win_now": round(now_g * v_now.get("win", 0.0), 4),
           "title_now": round(title_now, 5), "title_later": round(title_later, 5),
           "playoff_now": round(playoff_now, 5), "playoff_later": round(playoff_later, 5),
           "title_total": round(title_now + title_later, 5), "when": "now", "run_utc": None}
    starts_now = any(x.get("starts") and int(x.get("week", -1)) == week
                     for x in (step.get("importance") or {}).get("weeks") or [])
    if title_now + title_later <= 0:
        out["verdict"] = "not worth it"
        out["why"] = "it costs more in title odds this week than it adds later"
        return out
    out["verdict"] = "worth it"
    if now_g >= 0 or starts_now or step.get("kind") == "now" or drop_kickoff is None or drop_kickoff <= now:
        return out
    # It costs this week, he doesn't start this week, and the drop still plays: wait for the
    # first run after the drop's game, unless claiming now costs little or he's in demand.
    run = first_run_after((board.get("waivers") or {}).get("timing", {}).get("runs_utc"), drop_kickoff)
    risk = -title_now / title_later if title_later > 0 else None
    out["breakeven_risk"] = None if risk is None else round(risk, 3)
    hot = (trending or 0) >= HOT_ADDS
    if run and risk is not None and risk >= DEFER_MIN_RISK and not hot:
        out.update(when="after_drop_plays", run_utc=run,
                   run_sast=sast(datetime.fromisoformat(run.replace("Z", "+00:00"))) if sast else run)
    return out


def _poss(name: str) -> str:
    return name + ("'" if name.endswith("s") else "'s")


def text(st: dict, step: dict) -> str:
    """One line for Your moves."""
    add = (step.get("add") or {}).get("name") or "him"
    drop = (step.get("drop") or {}).get("name")
    pct = lambda x: f"{100 * x:+.1f}%"  # noqa: E731
    head = (f"This week {st['pts_now']:+.1f} pts ({pct(st['win_now'])} to win, {pct(st['playoff_now'])} playoff odds); "
            f"later weeks {st['pts_later']:+.1f} pts ({pct(st['title_later'])} title odds"
            + (f", {pct(st['playoff_later'])} playoff odds" if st.get("playoff_later") else "") + ").")
    if st.get("when") == "after_drop_plays":
        return (head + f" {drop} still plays for you this week and {add} wouldn't start, so claim him at the "
                f"{st.get('run_sast')} run instead: it's the first after {_poss(drop)} game and keeps this week's points. "
                f"Only claim now if you think there's a {round(100 * st['breakeven_risk'])}%+ chance someone takes him first.")
    if st.get("verdict") == "not worth it":
        return head + " Not worth it: this week matters more than what he adds later."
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
