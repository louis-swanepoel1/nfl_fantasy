"""What a waiver move is worth, and when to make it: a small decision table.

A point this week is not worth a point in Week 16. This week's matchup can swing the
playoff race (Week 12 of 2026: playoffs 58% with a win, 9% with a loss), so each move is
scored on the owner's goals (config.json "goals"): playoff odds, title odds and the odds
of not finishing last, weighted, week by week.

- Regular-season week w: change in win chance = points gained × the win-probability
  slope at that week's projected margin (normal approximation: slope = φ(z)/σ with
  z = Φ⁻¹(win chance) and σ from this week's simulated score spread); then × the gaps in
  playoff, title and last-place odds between winning and losing that week (league_sim swing).
  Where the league plays a median game (league_average_match), a point also moves the chance
  of beating the median (slope at that week's median chance, on my own score's spread), a second
  win point (median_slope, shared with week_help). Each win point is priced by what it alone does
  to my odds (league_sim swing gap_h / gap_m: the exact counterfactual), so neither counts twice.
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

from weekkeys import wk_get


def whole_pct(x) -> int:
    """A chance as a whole percent, halves up like the page's Math.round (Python's round() goes to even,
    so 36.5 read 36 here and 37 on the hero, 18 Dec 2026)."""
    return int(math.floor(round(100 * float(x or 0), 6) + 0.5))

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


MEDIAN_SD_FACTOR = math.sqrt(1 + math.pi / 22)


def median_slope(board: dict, beat_prob: float | None, tau: float = 0.0) -> float:
    """Change per projected point in my chance of beating the league median, at that chance
    (normal approximation on my own score's spread). 0 when the league plays no median game
    (`league_odds.median_game` False, from Sleeper's `league_average_match`) or the chance is unknown.
    One rule for week_help and week_values."""
    if beat_prob is None or (board.get("league_odds") or {}).get("median_game") is False:
        return 0.0
    m = board.get("matchup") or {}
    try:
        sd = (m["my_p90"] - m["my_p10"]) / (2 * Z90)
    except (KeyError, TypeError):
        sd = 0.0
    # The other 11 teams' median moves too: the sample median's variance is about π/(2·11) of a
    # team's, so the margin over it has SD × √(1 + π/22).
    sd = sd if sd > 1 else 25.0
    if tau:      # a later week (week_values later_sd): my own season-strength doubt too (R5 section 3)
        sd = math.sqrt(sd * sd + tau * tau)
    return slope(beat_prob, sd * MEDIAN_SD_FACTOR)


GOALS = {"playoffs": 1.0, "title": 1.0, "avoid_last": 0.5}   # config.json "goals" overrides


def goals(board: dict) -> dict:
    g = dict(GOALS)
    g.update({k: float(v) for k, v in (board.get("goals") or {}).items() if k in GOALS})
    return g


def config_goals() -> dict:
    """The owner's goals from config.json ("goals"), over GOALS: what board["goals"] holds."""
    import json
    from pathlib import Path
    try:
        cfg = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text())
    except (OSError, ValueError):
        cfg = {}
    return goals({"goals": cfg.get("goals") or {}})


def bracket_week_shares(week_goal: dict | None, g: dict | None = None) -> dict:
    """Playoff weeks' share of a full week for bids and drop costs (bid_value.week_weights), from the
    brackets (league_sim bracket block, a team's week_goal: the chance it plays a title game and a
    last-place game that week): title × P(title game) + avoid_last × P(last-place game), over the
    largest goal weight. A bye, a place game and a season over count 0 (they decide no goal)."""
    g = g or dict(GOALS)
    top = max(g.values()) or 1.0
    out = {}
    for w, x in (week_goal or {}).items():
        share = (g.get("title", 0.0) * (x.get("title") or 0.0) + g.get("avoid_last", 0.0) * (x.get("last") or 0.0)) / top
        out[int(w)] = round(min(max(share, 0.0), 1.0), 4)
    return out


def week_values(board: dict, later_sd: bool = False) -> dict:
    """{week: per projected point: "win" (Δ win chance), "median" (Δ chance of beating the league
    median, 0 without a median game), "title", "playoff", "last" (Δ chance of
    NOT finishing last) and "utility" (the owner's goals: playoffs, title, avoid last, weighted)}.
    later_sd (R5 section 3, reports/redo_r5_team_weight.md): weeks after this one price a point on league
    odds' spread, sqrt(card sd^2 + 2 TAU^2) head to head and sqrt(sd_me^2 + TAU^2) for the median, not this
    week's card alone (which reads later weeks about 2.6x the simulator's). Read only by team_weight's "team"
    table (ledger logging); the claim, wait and skip lines keep today's numbers until the owner rules."""
    lo = board.get("league_odds") or {}
    m = board.get("matchup") or {}
    g = goals(board)
    sd = margin_sd(m)
    tau = 0.0
    if later_sd:
        import league_sim
        tau = league_sim.odds_tau()
    me = next((t for t in lo.get("teams") or [] if t.get("me")), {}) or {}
    title = me.get("title_prob") or 0.0
    out = {}
    for s in lo.get("swing") or []:
        wp, pm = s.get("win_prob"), s.get("median_prob")
        if s.get("week") == board.get("week"):
            wp = m["win_prob"] if m.get("win_prob") is not None else wp
            pm = m["beat_median_prob"] if m.get("beat_median_prob") is not None else pm
        if wp is None or s.get("playoff_if_win") is None:
            continue
        later = bool(tau) and s.get("week") != board.get("week")
        k = slope(wp, math.sqrt(sd * sd + 2 * tau * tau) if later else sd)
        # A decided week has no "if you lose" (or "if you win") case: no swing then.
        gap = lambda a, b: 0.0 if s.get(a) is None or s.get(b) is None else s[a] - s[b]  # noqa: E731
        gh, gm = s.get("gap_h"), s.get("gap_m")
        km = median_slope(board, pm, tau if later else 0.0) if gm else 0.0
        if gh:
            # A point buys k of a head-to-head win point and, with a median game, km of a median
            # win point. Each is priced by what that one win point does to my odds (league_sim's
            # exact counterfactual: only my result that week flips, the standings re-ranked), so
            # neither is counted twice and season-long strength doesn't leak in.
            d = lambda key: k * (gh.get(key) or 0.0) + km * ((gm or {}).get(key) or 0.0)  # noqa: E731
            v = {"win": k, "median": km, "title": d("title"), "playoff": d("playoff"), "last": -d("last")}
        else:                            # an older board: the gap between the if-win and if-lose odds
            v = {"win": k, "median": 0.0,
                 "title": k * gap("title_if_win", "title_if_lose"),
                 "playoff": k * gap("playoff_if_win", "playoff_if_lose"),
                 "last": k * gap("last_if_lose", "last_if_win")}
        v["utility"] = g["playoffs"] * v["playoff"] + g["title"] * v["title"] + g["avoid_last"] * v["last"]
        out[s["week"]] = v
    # Playoff weeks: either bracket. In the championship bracket a win moves my title odds; in
    # the toilet bowl a loss moves me toward last (league_sim playoff_swing).
    for s in lo.get("playoff_swing") or []:
        if s.get("p_play") is None or s.get("win_prob") is None:
            continue
        later = bool(tau) and s.get("week") != board.get("week")
        k = slope(s["win_prob"], math.sqrt(sd * sd + 2 * tau * tau) if later else sd) * s["p_play"]
        v = {"win": k,
             "title": k * ((s.get("title_if_win") or 0) - (s.get("title_if_lose") or 0)),
             "playoff": 0.0,
             "last": k * ((s.get("last_if_lose") or 0) - (s.get("last_if_win") or 0))}
        v["utility"] = g["title"] * v["title"] + g["avoid_last"] * v["last"]
        out[s["week"]] = v
    k0 = slope(0.5, math.sqrt(sd * sd + 2 * tau * tau))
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
    dead = dead_weeks(board)
    # A week that decides no goal (a playoff bye, a place game, a season over) has no "now" and no
    # gain: the move is judged on the weeks that count (gap hunt, 17 Dec 2026).
    gains = {w: g for w, g in weekly_gains(step, week).items() if w not in dead}
    if (step.get("add") or {}).get("pos") in KDEF_POS \
            and week >= ((board.get("league_odds") or {}).get("playoff_week_start") or 15):
        # A K or DEF is re-claimed week to week in the playoffs (one switch a run, like a stream): a later
        # week after the first that counts where mine is better is a switch back, never a loss that
        # vetoes that game (bid_value.importance reads the same).
        first = min(gains, default=None)          # the first week that counts keeps its sign
        gains = {w: (g if w == first else max(g, 0.0)) for w, g in gains.items()}
    now_g = gains.get(week, 0.0)
    v_now = wk_get(wv, week) or {}             # week keys read one way (weekkeys)
    later = {w: g for w, g in gains.items() if w != week}
    agg = lambda key, gs: sum(g * (wk_get(wv, w) or {}).get(key, 0.0) for w, g in gs.items())  # noqa: E731
    out = {"pts_now": round(now_g, 2), "pts_later": round(sum(later.values()), 2),
           **({"no_game_now": True} if week in dead else {}),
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


def marks(st: dict) -> str:
    """The stakes as marks, zero items left out: "Now +0.3 pts, win +1.2% · Later +2.6 pts, playoffs +0.6%,
    title +0.4%" (owner, 2 Dec: one fact once, marks before sentences). A part with nothing in it reads "0"."""
    def part(label, pts, odds):
        items = [f"{name} {100 * v:+.1f}%" for name, v in odds if round(100 * v, 1) != 0]
        head = f"{label} {pts:+.1f} pts" if round(pts, 1) != 0 else (label if items else f"{label} 0")
        return head + (", " if round(pts, 1) != 0 and items else " " if items else "") + ", ".join(items)
    later = part("Later", st["pts_later"], [("playoffs", st["playoff_later"]), ("title", st["title_later"]),
                                            ("avoid last", st["last_later"])])
    if st.get("no_game_now"):        # no game that counts this week: nothing to say about "now"
        return later
    now = part("Now", st["pts_now"], [("win", st["win_now"]), ("playoffs", st["playoff_now"]),
                                      ("avoid last", st["last_now"])])
    return f"{now} · {later}"


def text(st: dict, step: dict) -> str:
    """One line for Your moves: the marks, then the decision only where the verdict pill can't say it
    (wait's run and the claim risk against its break-even)."""
    drop = (step.get("drop") or {}).get("name")
    head = marks(st)
    p = st.get("p_taken")
    if st.get("when") == "after_drop_plays":
        return (head + f". Wait for the {st.get('run_sast')} run, after {_poss(drop)} game: "
                f"{round(100 * p)}% he's taken first (break-even {round(100 * st['breakeven_risk'])}%).")
    if st.get("verdict") == "not worth it":
        return head + (". It costs more than it adds in the games that count." if st.get("no_game_now")
                       else ". This week matters more.")
    if p is not None and st.get("breakeven_risk") is not None:
        return (head + f". {round(100 * p)}% he's taken before {_poss(drop)} game "
                f"(break-even {round(100 * st['breakeven_risk'])}%).")
    return head + "."


MIN_HELP = 0.005   # a move for this week must add 0.5 points of win (or beat-the-median) chance


def week_help(board: dict, pts: float) -> float:
    """Change in this week's chance of winning the matchup, plus of beating the league median
    when the league plays one, from `pts` more projected points (normal approximation)."""
    m = board.get("matchup") or {}
    help_ = 0.0
    if m.get("win_prob") is not None:
        help_ += pts * slope(m["win_prob"], margin_sd(m))
    help_ += pts * median_slope(board, m.get("beat_median_prob"))
    return help_


def decided(board: dict) -> str | None:
    """'won' / 'lost' when nothing this week can move the result by MIN_HELP (a 3-point swing
    moves neither the matchup nor the median by that much), else None."""
    m = board.get("matchup") or {}
    if m.get("win_prob") is None or abs(week_help(board, 3.0)) >= MIN_HELP:
        return None
    return "won" if m["win_prob"] >= 0.5 else "lost"


def no_stakes(board: dict) -> str | None:
    """Why this week's result can't move any of my goals, from the brackets (board.bracket.now,
    scripts/bracket.py), or None: no game this week (a bye, a season over), or a place game (3rd or
    5th place: neither the title nor last place)."""
    import bracket
    tw = (board.get("bracket") or {}).get("now") or {}
    why = bracket.no_game_reason(tw)
    if why:
        return why[0].lower() + why[1:]
    if tw.get("state") == "game" and tw.get("stakes") == "place":
        p = tw.get("place")
        what = (f"the {p}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(p, 'th') }-place game" if tw.get("bracket") == "winners"
                and isinstance(p, int) else "a place game in the toilet bowl" if tw.get("bracket") == "losers"
                else "a place game")     # toilet-bowl place games count from the bottom (draft_board.final_places)
        return f"your Week {tw.get('week')} game is {what}: it decides none of your goals"
    return None


KDEF_POS = ("K", "DEF")
LATER_MIN = 0.5      # later-week lineup points (unweighted) a move needs to be more than "this week only"
LATER_ROS_MIN = 0.05  # or its rest of season a weighted week (gain_ros)


def dead_weeks(board: dict) -> set:
    """Playoff weeks that decide none of my goals, so a gain then is worth nothing: from the bracket
    odds (my week_goal: no title or last-place game possible: a bye, a place game, a season over),
    else from the brackets alone (board.bracket.weeks: a bye or out). Empty in the regular season."""
    lo = board.get("league_odds") or {}
    me = next((t for t in lo.get("teams") or [] if t.get("me")), None) if lo.get("bracket") else None
    if me is not None:
        return {w for w, v in bracket_week_shares(me.get("week_goal"), goals(board)).items() if v <= 0}
    import bracket
    weeks = (board.get("bracket") or {}).get("weeks") or {}
    return {int(w) for w in weeks if not bracket.plays(weeks, w)}


def future_value(step: dict, week: int | None, dead: set | None = None) -> bool:
    """Does the move add anything after this week (rest of season, or a later week's start)? The one
    test for "this week only": waivers' rows set this_week_only = not future_value (review N4).
    dead: later weeks that decide nothing (dead_weeks): their gains don't count. gain_ros is already
    weighted by the same goal weights (bid_value.week_weights), so it is 0 when every later week is dead."""
    later = sum(g for w, g in weekly_gains(step, week).items() if w != week and g > 0 and w not in (dead or ()))
    return later >= LATER_MIN or (step.get("gain_ros") or 0.0) > LATER_ROS_MIN


def prune_plan(board: dict) -> None:
    """Moves whose only value is this week, when they can't move this week's result, leave the
    plan (owner, 28 Nov: 'I'm 100% likely to win: why claim the Patriots?'). They go to
    plan.not_needed with the reason, and their fallbacks with them."""
    plan = ((board.get("waivers") or {}).get("plan") or {})
    steps = plan.get("steps") or []
    if not steps:
        return
    week = board.get("week")
    m = board.get("matchup") or {}
    ns = no_stakes(board)        # playoff weeks: no game, or a place game (bracket.py)
    dead = dead_weeks(board)     # later weeks with no goal game: their gains don't keep a move
    keep, gone = [], []
    for s in steps:
        if s.get("fallback_of") is not None:
            keep.append(s)
            continue
        pts = s.get("gain_week")
        if pts is None:
            pts = weekly_gains(s, week).get(week, 0.0)
        if future_value(s, week, dead) or (not ns and abs(week_help(board, pts or 0.0)) >= MIN_HELP):
            keep.append(s)
        else:
            s["not_needed"] = (f"{(pts or 0):+.1f} pts, this week only: " + (ns if ns else
                               f"{whole_pct(m.get('win_prob'))}% to win either way"
                               + (f", {whole_pct(m['beat_median_prob'])}% to top the median"
                                  if m.get("beat_median_prob") is not None else "")))
            gone.append(s)
    changed = True
    while changed:              # fallbacks (and fallbacks of fallbacks) go with their move
        changed = False
        gone_orders = {s.get("order") for s in gone}
        for s in list(keep):
            if s.get("fallback_of") is not None and s["fallback_of"] in gone_orders:
                s["not_needed"] = "Fallback for a move that isn't needed"
                keep.remove(s)
                gone.append(s)
                changed = True
    if gone:
        names = {(s.get("add") or {}).get("name") for s in gone}
        plan["steps"] = keep
        plan["not_needed"] = gone
        if any((s.get("add") or {}).get("pos") == "DEF" for s in gone):
            plan["outcomes"] = []
        for r in plan.get("later_runs") or []:
            r["retry"] = [x for x in r.get("retry") or [] if x.get("name") not in names]
            r["too_late"] = [x for x in r.get("too_late") or [] if x not in names]
        plan["later_runs"] = [r for r in plan.get("later_runs") or []
                              if r.get("retry") or r.get("too_late") or r.get("alternatives")]
        # The K/DEF cards follow the plan (waivers.kdef_advice_from_plan ran before this): a stream or switch
        # that left the plan is a hold with the reason, never "Stream X ...; drop Y" beside "No moves needed".
        why = {(s.get("add") or {}).get("id"): s.get("not_needed") for s in gone}
        for key in ("kicker", "defense"):
            kd = (board.get("waivers") or {}).get(key) or {}
            kd_adv = kd.get("advice") or []
            for i, a in enumerate(kd_adv):
                if a.get("kind") in ("stream", "pivot") and a.get("player_id") in why:
                    kd_adv[i] = {"kind": "hold", "streamed": a.get("player_id"),
                                 "text": f"No move needed: {why[a['player_id']]}"}
        plan["spend"] = sum(s.get("bid") or 0 for s in keep if s.get("fallback_of") is None)
        if plan.get("faab_left") is not None:
            plan["left_after"] = plan["faab_left"] - plan["spend"]
    d = "no_stakes" if ns else decided(board)
    if d:
        plan["decided"] = d
        if ns:
            plan["decided_why"] = ns
        # This week's K/DEF streams can't change the result either.
        for key in ("kicker", "defense"):
            for a in ((board.get("waivers") or {}).get(key) or {}).get("advice") or []:
                if a.get("kind") == "stream":
                    a.update(kind="hold", streamed=a.get("player_id"),
                             text=(f"No stream needed: {ns}. " if ns else "No stream needed: this week is decided. ")
                             + (a.get("text") or ""))


def weigh_plan(board: dict, players: list[dict], now: datetime, trending: dict | None = None, sast=None) -> None:
    """Annotates board.waivers.plan steps with their stakes and timing (in place), after
    dropping this-week-only moves that can't change this week's result (prune_plan)."""
    prune_plan(board)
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
