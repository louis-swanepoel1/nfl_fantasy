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

League-wide: computed once per build on the shared Ctx (model.shared) and attached to every
league member's board. Standard library only.
"""
from __future__ import annotations

from datetime import datetime, timezone

import gameclock as GC
import lineup as LU
import status as AV
from sources import iso, nflverse_team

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


def rows(ctx, inp, now: datetime | None = None, week: int | None = None, range_fn=None) -> dict:
    """The section: {"week", "slots", "ps", "g", "rows"}. See reports/start_sit_build.md for the keys.
    week: the board's week (This week's: board["week"]); now: the board's clock (build_board's now_).
    range_fn(pos, mean, p_play, shown, healthy) -> range dict (default sim.published_range)."""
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

    out, games_out = [], {}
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
        if g and team not in games_out:   # opponent and kickoff once per team (the section's "g")
            games_out[team] = {"op": g.get("opp"), "ko": iso(ko) if ko else None}
        st, body = (None, None) if locked else _listing(inp, pid, sp, team, report)
        if st and not AV.is_healthy(st):
            row["st"] = AV.norm(st)
            if body:
                row["bp"] = body
        if locked:
            row["lk"], row["gs"] = 1, GC.state(ko, now)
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
        row.update(v=v, h=h, pp=None if pp is None else round(float(pp), 3))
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
        if not locked and AV.in_doubt(st, pp, hurt):
            row["d"] = 1                                  # in doubt: the page's asterisk
        out.append(row)
    order = {p: i for i, p in enumerate(POSITIONS)}
    out.sort(key=lambda r: (order[r["p"]], r["v"] is None, -(r["v"] or 0.0), r["n"]))
    # No team names: another member's board never names the owner's team (CLAUDE.md, every member's
    # board); the page names a roster id from data/teams.json or the board it has.
    return {"week": wk, "slots": slots, "ps": ps, "g": games_out, "rows": out}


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
