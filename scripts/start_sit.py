"""Start/sit: any player who could be compared this week, in one compact list (board.start_sit).

The page's Start/sit tab lets the viewer pick any two players and lights the one to start (owner, 14
Dec 2026: "Absolutely any player can be selected"; no preselected pair). Rows: every rostered player
and every QB/RB/WR/TE/K/DEF on an NFL team in Sleeper's player file who isn't marked inactive; one
our model has no number for reads v null with a reason ("no projection", "on bye", "ruled out").
Nothing pairwise is worked out here: each row carries the number the lineup already ranks him on,
and the page compares two rows. The week and clock are This week's (board["week"], build_board's
now and gameclock.kicked_off, as model.lock_played).

The number ("v") is the one Your lineup picks starters on (model._score / slot_value without a sub):
his row's exp_pts, our own model's value = chance of playing x value if he plays (the median at
QB/RB/WR/TE, CLAUDE.md "Median, not mean"). It is read from the same place the board's rows read it,
never worked out again:
- before kickoff, ctx.matrix_values (after the blend and teammate-in-doubt mixes, which update it in
  place on the shared Ctx);
- after kickoff (CLAUDE.md "Games under way or over"), what was known before kickoff, in the
  board's order: the ledger's entry published before his kickoff (model.use_published reads the
  same ledger.pregame), else ctx.pregame_values, else today's value. Points so far sit beside it.
A player the lineup would never start this week (ruled out, Doubtful, on bye: model._available) is
marked "x"; one ruled out (status.is_out_now, not hurt in the game just played: model.hurt_pending)
reads chance 0 and number 0, as the lineup counts him.
Sleeper's projection never enters a row (m["sleeper"] is not read).

The floor and ceiling are the lineup rows' range: sim.published_range on the same inputs
(sim.matchup_block), or the range the ledger published before kickoff.

Each player's next game still to play (owner, 14 Dec 2026: "These matchups have passed already ... This
should never happen"): a game this week that is over is never offered as the matchup.
- to come: this week's game and number (above);
- under way: this week's, live (the number known before kickoff, points so far);
- final, or on bye once the week is under way: his NEXT week's game. wk = next week, the opponent and
  lines from gn[team] (the same readers, ctx.cur.lines(team, wk + 1)), and the number our own model
  has for that game (ctx.next_values: the one Future lineups and Coming weeks start from, never worked
  out a second way): healthy (the median) x his chance for that week, the absence rule's
  (waivers.ros_priced -> ros.p_back, as coming.week_absence reads it) where it priced him, else the
  model's p_play; in a reserve (IR) spot or on a reserve list, 0 and out (week_value.no_game, the rule Future
  lineups reads). wp = his points this week. Missing from next_values: no number, why "no projection
  yet"; no next_values in the build at all (a fast build with no full build's copy): why says so.
Every row still to come or under way also carries nx, the same next-week fields, so the page moves a
game its own clock sees end after the build to the next week too (index.html ssEff).

League-wide: computed once per build on the shared Ctx (model.shared) and attached to every
league member's board. Standard library only.
"""
from __future__ import annotations

from datetime import datetime, timezone

import gameclock as GC
import lineup as LU
import status as AV
import week_value as WV
from sources import iso, nflverse_team
from weekkeys import wk_get

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
FA = "fa"              # the owner key of a free agent (as ledger_wide.FA)


def _r1(x):
    return None if x is None else round(float(x), 1)


def _rostered(inp) -> tuple[dict, set]:
    """({player id: roster id} for every rostered player, {ids in a reserve (IR) slot})."""
    import ledger_wide
    rosters = list(inp.rosters or (inp.waiver or {}).get("rosters") or [])
    reserve = {str(pid) for r in rosters for pid in (r.get("reserve") or [])}
    own = ledger_wide.rostered(rosters)
    for pid in inp.roster_players or []:              # the board's own team, whatever the league list says
        own.setdefault(str(pid), inp.roster_id)
    reserve |= {str(pid) for pid in inp.reserve or []}
    return own, reserve


def _report_index(inp) -> dict:
    """{gsis id or (name, team): report status} for this week's nflverse injury report."""
    from sources import norm_name
    out = {}
    for r in inp.injuries or []:
        try:
            if int(r["week"]) != inp.week:
                continue
        except (KeyError, TypeError, ValueError):
            continue
        st = r.get("report_status") or None
        if r.get("gsis_id"):
            out[r["gsis_id"]] = st
        out[(norm_name(r.get("full_name") or ""), r.get("team"))] = st
    return out


def _listing(inp, pid: str, sp: dict, team, report: dict) -> tuple:
    """(status, body part) this week: live, the more serious of Sleeper's injury and roster status and
    the nflverse report (CLAUDE.md, matrix.merge_live_report); a replay reads the report alone."""
    from sources import norm_name
    gsis = (inp.id_map or {}).get(pid)
    rep = report.get(gsis) if gsis else None
    if rep is None:
        rep = report.get((norm_name(sp.get("full_name") or ""), team))
    if inp.injury_source != "sleeper":
        return rep, None
    st = AV.more_serious(AV.more_serious(sp.get("injury_status") or None, rep),
                         sp.get("status") if AV.SEVERITY[AV.category(sp.get("status"))] >= 3 else None)
    return st, sp.get("injury_body_part") or None


# Public names for the card's weeks (model.build_board -> week_value.card_weeks): the same listing Start/Sit reads.
report_index = _report_index
listing = _listing


def _pregame(inp, pid: str) -> dict | None:
    import ledger
    e = ledger.pregame((inp.published or {}).get(pid))
    return e if e and e.get("exp_pts") is not None else None


def _three(r: dict | None) -> list | None:
    if not r or r.get("p10") is None or r.get("p90") is None:
        return None
    return [r.get("p10"), r.get("p50"), r.get("p90")]


def _candidates(inp, owner: dict, values: dict) -> list[str]:
    """Every player who could be compared this week (owner, 14 Dec 2026: "Absolutely any player can be
    selected"): every rostered player, every player our model values, and every QB/RB/WR/TE/K/DEF on
    an NFL team in Sleeper's player file who isn't marked inactive. Rostered first, then by id."""
    seen = dict.fromkeys(str(p) for p in owner)
    for pid in values:
        seen.setdefault(str(pid))
    for pid, sp in (inp.sleeper_players or {}).items():
        pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
        if pos in POSITIONS and (sp.get("team") or pos == "DEF") and sp.get("active", True) is not False:
            seen.setdefault(str(pid))
    return list(seen)


def _team_context(ctx, inp, wk: int, team: str, g: dict, sched: dict, now) -> dict:
    """What the game is, once per team (owner, 14 Dec 2026: game script, weather, total and team points, not
    the kickoff time): spr his team's spread (+ favoured), tot the over/under, imp his team's implied
    points (the lineup rows' formula, model.Ctx's d.lines), px 1 when the lines are our estimate, and wx the
    weather the model reads (features.game_weather): w wind mph, f temperature F, r rain mm (only when
    there is some), rf "dome" or "closed". No weather read (the 8 mph stand-in, no venue): no wx."""
    out = {}
    try:
        spread, total, proxy = ctx.cur.lines(team, wk)
        stand_in = proxy and (spread, total) == (0.0, 44.0)   # d.lines' no-data stand-in: show nothing, never a guess
        if spread is not None and total is not None and not stand_in:
            out.update(spr=_r1(spread), tot=_r1(total), imp=round(total / 2 + spread / 2, 1))
            if proxy:
                out["px"] = 1
    except Exception:  # noqa: BLE001  (no lines rather than no row)
        pass
    sg = sched.get(team)
    if sg:
        try:
            import features as F
            roof = sg.get("roof")
            if roof in ("dome", "closed"):
                out["wx"] = {"rf": roof}
            else:
                import game_wx as WX
                wx = F.game_weather(sg, True, now)
                if not wx.get("wind_missing") and wx.get("wind") is not None:
                    # game_weather stands 55F in for a missing temperature: show f only when the source had one.
                    src = wx.get("source") or ""
                    tf = (F.num(sg.get("temp"), None) if src == "schedule"
                          else (WX.pregame_forecast(sg) or {}).get("temp_f") if "before kickoff" in src
                          else wx.get("temp_f"))
                    w = {"w": round(float(wx["wind"]))}
                    if tf is not None:
                        w["f"] = round(float(wx["temp_f"]))
                    if (wx.get("rain_mm") or 0) >= 0.1:
                        w["r"] = round(float(wx["rain_mm"]), 1)
                    out["wx"] = w
        except Exception:  # noqa: BLE001  (no weather rather than a guess)
            pass
    return out


def _usage(ctx, pid: str, sp: dict, pos: str, season: int):
    """A player's volume and form from the profile Your lineup uses (ctx.profile, the same role): sh weighted
    target share, s4 last-4 share, cs weighted carry share (RB), sn snap share over his last 3 games played,
    l3 his last 3 games' points average (league scoring), at / ca a QB's passes and carries a game. Only
    what exists; None when he has no profile."""
    import model
    prof = ctx.profile(pid, sp) if pos in ("QB", "RB", "WR", "TE") else None
    if not prof or not prof.get("matched"):
        return None
    r = prof["role"]
    played = [x for x in r["games"] if x["played"] and x.get("row") and x["season"] == season][:3]
    if not played:
        played = [x for x in r["games"] if x["played"] and x.get("row")][:3]
    u = {}
    if pos in ("RB", "WR", "TE") and r["window"]:
        u["sh"], u["s4"] = round(r["share"], 3), round(r["share_l4"], 3)
        if pos == "RB":
            u["cs"] = round(r["carry_share"], 3)
    snaps = [x["snap"] for x in played if x.get("snap")]
    if snaps:
        u["sn"] = round(sum(snaps) / len(snaps), 2)
    if played:
        try:
            pts = [model.total_points(x["row"], ctx.s, pos) for x in played]
            u["l3"] = round(sum(pts) / len(pts), 1)
        except Exception:  # noqa: BLE001
            pass
        if pos == "QB":
            att = [model.num(x["row"].get("attempts")) for x in played]
            car = [model.num(x["row"].get("carries")) for x in played]
            u["at"], u["ca"] = round(sum(att) / len(att), 1), round(sum(car) / len(car), 1)
    return u or None


def _pback_reader(ctx, inp, wn: int):
    """pid, sp -> the chance he is back by week wn from the absence rule (waivers.ros_priced's
    ros.p_back, the card's, Future lineups' and Coming weeks' one reading), or None where the rule
    didn't price him. Return timelines are made once per build (waivers.shared_returns)."""
    import waivers
    box = {}

    def read(pid, sp):
        if "ret" not in box:
            try:
                box["ret"] = waivers.shared_returns(ctx, inp)
            except Exception:  # noqa: BLE001  (the curve by status still applies without it)
                box["ret"] = None
        ros = waivers.ros_priced(ctx, inp, pid, sp, box["ret"])
        pb = (ros or {}).get("p_back")
        x = wk_get(pb, wn) if pb else None
        return None if x is None else float(x)
    return read


def _next_fields(pid: str, sp: dict, pos: str, team, wn: int, has_game: bool, nvals: dict, st,
                 reserve: set, range_fn, pback, next_h=None) -> dict:
    """The row's fields for his game in week wn (next week): v, h, pp, r, rp, x, d, why, st. The
    number is our model's for that game (ctx.next_values), healthy x the chance for that week: the
    absence rule's chance he is back (pback) where it priced him, else the model's p_play."""
    import coming
    import model
    if wn > model.LAST_REG_WEEK:
        return {"v": None, "x": 1, "why": "season over"}
    if not team:
        return {"v": None, "x": 1, "why": "no team"}
    if not has_game:
        return {"v": None, "x": 1, "why": "on bye"}
    if not nvals:
        return {"v": None, "x": 1, "why": f"Week {wn} projections aren't in this build"}
    m = nvals.get(pid)
    if not m or m.get("healthy") is None:
        return {"v": None, "x": 1, "why": "no projection yet"}
    mean = round(float(m.get("mean", m["healthy"])), 1)
    pb = None
    if st and not AV.is_healthy(st):
        try:
            pb = pback(pid, sp)
        except Exception:  # noqa: BLE001  (the model's chance stands)
            pb = None
    # The one per-week number (week_value: Future lineups reads the same): median x chance, 0 when ruled out.
    healthy = next_h(pid, sp, m, st) if next_h else m["healthy"]     # week_value.next_healthy: the card's too
    # No game for his fantasy team (a reserve list, an IR spot): 0 and out, Future lineups' rule (week_value.no_game).
    no = WV.no_game(st, pid in reserve)
    v, h, pp, ruled_out = WV.number(healthy, 0.0 if no else WV.chance(pb, m.get("p_play", 1.0), st))
    out = {"why": "ruled out"} if ruled_out else {}
    out.update(v=v, h=h, pp=round(pp, 3))
    if v or pp:
        try:
            rng = range_fn(pos, mean, pp, v, h)
        except Exception:  # noqa: BLE001
            rng = None
        r3 = _three(rng)
        if r3:
            out["r"] = r3
        plays = _three((rng or {}).get("plays"))
        if plays:
            out["rp"] = plays
    if pp < coming.P_BACK_AVAILABLE:
        out["x"] = 1                                      # the week's lineup wouldn't start him (coming.week_absence)
    if AV.in_doubt(None, pp, pos=pos):
        out["d"] = 1
    if st and (AV.expected_out(st) or AV.is_long_term(st)):
        out["st"] = AV.norm(st)                           # the reason for his chance; a leftover Questionable isn't one
    return out


def rows(ctx, inp, now: datetime | None = None, week: int | None = None, range_fn=None, pback=None) -> dict:
    """The section: {"week", "slots", "ps", "g", "wn", "gn", "rows"}. See reports/start_sit_build.md and
    reports/start_sit_next_game.md for the keys.
    week: the board's week (This week's: board["week"]); now: the board's clock (build_board's now_).
    range_fn(pos, mean, p_play, shown, healthy) -> range dict (default sim.published_range).
    pback(pid, sp) -> the absence rule's chance he is back by next week, or None (default: waivers.ros_priced)."""
    import model
    if range_fn is None:
        import sim
        rp = sim.load_range_params()
        range_fn = lambda pos, mean, pp, shown, healthy: sim.published_range(   # noqa: E731
            pos, mean, pp, range_params=rp, shown=shown, healthy=healthy)
    now = now or inp.now or datetime.now(timezone.utc)
    wk = inp.week if week is None else week
    slots = LU.starting_slots((inp.league or {}).get("roster_positions"))
    games = {t: g for (t, w), g in ctx.cur.games.items() if w == wk}
    wn = wk + 1
    games_n = {t: g for (t, w), g in ctx.cur.games.items() if w == wn} if wn <= model.LAST_REG_WEEK else {}
    nvals = getattr(ctx, "next_values", None) or {}
    if pback is None:
        pback = _pback_reader(ctx, inp, wn)
    next_h = lambda pid, sp, m, st: WV.next_healthy(ctx, pid, sp, wk, m, st)  # noqa: E731
    under_way = any(GC.kicked_off(g.get("kickoff"), now) for g in games.values())
    values = getattr(ctx, "matrix_values", None) or {}
    pregame = getattr(ctx, "pregame_values", None) or {}
    owner, reserve = _rostered(inp)
    report = _report_index(inp)
    sps = inp.sleeper_players or {}
    scoring = (inp.league or {}).get("scoring_settings") or {}
    sleeper_pts = {}
    for m in inp.matchups or []:
        for pid, x in (m.get("players_points") or {}).items():
            sleeper_pts[str(pid)] = x
    lines = getattr(inp, "live_lines", None) or {}
    # The slots each position can fill, from the league's roster_positions (lineup.can_start): one
    # map for the section, since a row's slots follow from his position alone.
    ps = {}
    for pos in POSITIONS:
        ps[pos] = list(dict.fromkeys(s for s in slots if LU.can_start(pos, s)))

    sched, sched_n = {}, {}
    for sg in getattr(inp, "schedule", None) or []:
        if str(sg.get("season")) == str(getattr(inp, "season", "")):
            for w_, d_ in ((wk, sched), (wn, sched_n)):
                if str(sg.get("week")) == str(w_):
                    d_[sg.get("home_team")] = d_[sg.get("away_team")] = sg
    out, games_out, games_next = [], {}, {}
    for pid in _candidates(inp, owner, values):
        sp = sps.get(pid) or {}
        pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
        if pos not in POSITIONS:
            continue
        team = nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        g = games.get(team)
        ko = g.get("kickoff") if g else None
        locked = GC.kicked_off(ko, now)                   # the same clock rule as This week (model.lock_played)
        rid = owner.get(pid, FA)
        row = {"id": pid, "n": model.player_name(pid, sp), "p": pos, "t": team, "o": rid}
        gn = games_n.get(team)
        if gn and team not in games_next:  # next week's game once per team (the section's "gn"), the same readers
            kn = gn.get("kickoff")
            games_next[team] = {"op": gn.get("opp"), "ko": iso(kn) if kn else None,
                                **_team_context(ctx, inp, wn, team, gn, sched_n, now)}
        # His game this week is over (or he's on bye and the week is under way): the matchup is next week's.
        conf = g.get("confirmed") if g else None         # a feed says it's over (gameclock confirmed final)
        moved = GC.game_over(ko, now, conf) if g else (under_way and bool(team))
        lst = _listing(inp, pid, sp, team, report)
        st, body = (None, None) if locked and not moved else lst
        # Next week reads his listing even while this week's game is under way (as his card's weeks do:
        # week_value.card_weeks), so the absence rule prices it the same way in both views.
        nxt = _next_fields(pid, sp, pos, team, wn, gn is not None, nvals, lst[0], reserve, range_fn, pback, next_h)
        if moved:
            try:
                u = _usage(ctx, pid, sp, pos, inp.season)
            except Exception:  # noqa: BLE001
                u = None
            if u:
                row.update(u)
            if g:
                pts = sleeper_pts.get(pid)
                if pts is None and lines and scoring:
                    import actuals
                    pts = actuals.score(lines.get(pid) or {}, scoring)
                if pts is not None:
                    row["wp"] = round(float(pts), 2)      # his points this week: shown small, never as the matchup
            row.update(nxt, wk=wn)
            if body and "st" in row:
                row["bp"] = body
            out.append(row)
            continue
        if g and team not in games_out:   # opponent and kickoff once per team (the section's "g")
            games_out[team] = {"op": g.get("opp"), "ko": iso(ko) if ko else None,
                               **_team_context(ctx, inp, wk, team, g, sched, now)}
        if body and "st" in nxt:
            nxt["bp"] = body
        if nxt.get("v") is not None:
            # For the page's clock: this game may end after the build. Without a number the page says
            # why from gn and nvx (on bye, no projection yet, not in this build), so nothing is kept.
            row["nx"] = nxt
        try:
            u = _usage(ctx, pid, sp, pos, inp.season) if g else None
        except Exception:  # noqa: BLE001  (no usage rather than no row)
            u = None
        if u:
            row.update(u)
        if st and not AV.is_healthy(st):
            row["st"] = AV.norm(st)
            if body:
                row["bp"] = body
        if locked:
            row["lk"], row["gs"] = 1, GC.state(ko, now, conf)
            pts = sleeper_pts.get(pid)
            if pts is None and lines and scoring:
                # Sleeper's lines for the week were fetched: no line for him is no stats, 0 so far
                import actuals
                pts = actuals.score(lines.get(pid) or {}, scoring)
            row["pts"] = None if pts is None else round(float(pts), 2)
        e = _pregame(inp, pid) if locked else None
        m = None if e else ((pregame.get(pid) if locked else None) or values.get(pid))
        if g is None or (e is None and (not m or m.get("value") is None or m.get("healthy") is None)):
            # a rostered player released to no NFL team isn't on bye: he has no game at all
            why = ("no team" if not team else "on bye" if g is None
                   else "ruled out" if AV.is_out_now(st) else "no projection")
            row.update(v=None, x=1, why=why)
            out.append(row)
            continue
        if e:
            v, h, pp, rng = e.get("exp_pts"), e.get("healthy_pts"), e.get("p_play"), e.get("range")
            mean, basis = e.get("mean_pts"), e.get("p_basis")
        else:   # as model.build_board turns a matrix value into its row
            v, h, pp = round(m["value"], 1), round(m["healthy"], 1), m.get("p_play")
            mean, basis, rng = round(m.get("mean", m["healthy"]), 1), m.get("p_basis"), None
        hurt = basis == "hurt" and (pp or 0) > 0          # model.hurt_pending
        if not locked and AV.is_out_now(st) and not hurt:
            v, pp, rng = 0.0, 0.0, None                   # ruled out: the lineup never starts him
            row["why"] = "ruled out"
        if rng is None:
            try:
                rng = range_fn(pos, mean if mean is not None else h, pp if pp is not None else 1.0, v, h)
            except Exception:  # noqa: BLE001  (no range rather than no row)
                rng = None
        row.update(v=v, h=h, pp=None if pp is None else round(float(pp), 4))   # players[].p_play's 4 decimals: one rounding
        r3 = _three(rng) if (v or pp) else None           # ruled out: no range to draw
        if r3:
            row["r"] = r3
        plays = _three((rng or {}).get("plays"))
        if plays:
            row["rp"] = plays
        pseudo = {"bye": False, "on_ir": pid in reserve, "injury": {"status": st},
                  "p_basis": basis, "p_play": pp}
        if not locked and not model._available(pseudo):
            row["x"] = 1                                  # the lineup won't start him this week
        if not locked and AV.in_doubt(st, pp, hurt, pos):
            row["d"] = 1                                  # in doubt: the page's asterisk
        out.append(row)
    order = {p: i for i, p in enumerate(POSITIONS)}
    out.sort(key=lambda r: (order[r["p"]], r["v"] is None, -(r["v"] or 0.0), r["n"]))
    # No team names: another member's board never names the owner's team (CLAUDE.md, every member's
    # board); the page names a roster id from data/teams.json or the board it has.
    sec = {"week": wk, "slots": slots, "ps": ps, "g": games_out, "wn": wn, "gn": games_next, "rows": out}
    if not nvals and wn <= model.LAST_REG_WEEK:
        sec["nvx"] = f"Week {wn} projections aren't in this build"   # a fast build with no full build's copy
    return sec


def attach(board: dict, ctx, inp, now=None) -> None:
    """board["start_sit"]: the league-wide rows, made once per build (model.shared) and given to every
    league member's board. A failure appends to inp.warnings and leaves the section out."""
    import model
    try:
        wk = board.get("week", inp.week)                  # This week's week, never a rule of its own
        sec = model.shared(ctx, ("start_sit", wk), lambda: rows(ctx, inp, now, week=wk))
        board["start_sit"] = dict(sec)
    except Exception as e:  # noqa: BLE001  (one section must not take the board down)
        inp.warnings.append(f"Start/sit unavailable ({type(e).__name__}: {e})")
