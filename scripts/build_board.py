"""Build data/board.json.

    python scripts/build_board.py              # live: the current/next week
    python scripts/build_board.py --week 12    # live data for a given week
    python scripts/build_board.py --replay 11  # pre-kickoff replay of a past week
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gameclock  # noqa: E402
import league_boards as LB  # noqa: E402
import ledger_wide as LW  # noqa: E402
from display import LEDGER_BOARD, page_board, public_board  # noqa: E402
from model import Ctx, Inputs, build_board  # noqa: E402
from sources import FIRST_SEASON, ROOT, Fetcher, kickoff_utc  # noqa: E402


def pick_week(schedule: list[dict], now: datetime) -> int:
    """The week a build serves (gameclock.roll_week): flips to next week once Monday night is over."""
    return gameclock.roll_week(schedule, now)


def last_finished_week(schedule: list[dict], now: datetime) -> int | None:
    """The latest week whose games are all final (gameclock.last_finished_week)."""
    return gameclock.last_finished_week(schedule, now)


def board_with_clock(inputs: Inputs, ctx: Ctx | None = None) -> dict:
    """model.build_board, which writes `board.clock` (gameclock.board_clock: build time, week, each
    team's kickoff, game length, last kickoff) before its suggestions run. Every team's board is
    built through this."""
    import season_state
    return season_state.finish(build_board(inputs, ctx), getattr(inputs, "season_state", None))


def offseason(inputs: Inputs, f, league: dict, nxt: dict | None, schedule_all: list[dict], warnings: list) -> None:
    """Off-season mode (scripts/season_state.py): set only when Sleeper marks the league complete. With
    a renewal, the renewed league's rosters, next season's traded picks and rounds replace this league's;
    without one, the finished league is read as it stands. In season nothing changes."""
    import season_state
    try:
        state = season_state.detect(league, nxt)
        if not state:
            return
        inputs.season_state = state
        if state["renewed"]:
            if not season_state.apply_renewal(inputs, season_state.renewed_inputs(f, state)):
                import keepers
                w_ = keepers.rollover_warning(league, nxt)
                if w_:
                    warnings.append(w_)
        if season_state.config_switch_ready(schedule_all, state["next_season"]) and state.get("next_league_id"):
            warnings.append(f"nflverse has {state['next_season']} games: set config.json's league_id to "
                            f"{state['next_league_id']}.")
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Off-season mode unavailable ({type(e).__name__}: {e})")


def game_feed(f, season: int, schedule_all: list[dict]) -> dict | None:
    """Sleeper's schedule feed for confirmed final (gameclock.sleeper_status), stamped on the season's
    schedule rows (gameclock.stamp): {(week, home, away): status}, or None when the fetch fails or the
    feed is unreadable (every game then on the clock rule; the board warns). Never raises."""
    try:
        status = gameclock.sleeper_status(
            f.sleeper_root_cached(gameclock.SLEEPER_SCHEDULE.format(season=season), GAME_STATUS_MAX_AGE))
    except Exception:  # noqa: BLE001  (no feed: the clock rule and the board's warning)
        status = None
    try:
        gameclock.stamp(schedule_all, season, status)
    except Exception:  # noqa: BLE001  (a schedule row we can't read: no feed at all, never a failed build)
        gameclock.stamp([g for g in schedule_all if isinstance(g, dict) and "week" in g
                         and "home_team" in g and "away_team" in g], season, None)
        status = None
    return status


def wrap_week(schedule: list[dict], now: datetime) -> tuple[int | None, bool]:
    """The Wrap's week and whether it is under way (owner, 7 Dec 2026). From a week's first kickoff
    the Wrap is about that week, until the board moves on (its last game is final by gameclock, the
    instant pick_week and last_finished_week move); before it, the last finished week, as before."""
    first, last = {}, {}
    for g in schedule:
        w, ko = int(g["week"]), kickoff_utc(g)
        first[w] = min(first.get(w, ko), ko)
        last[w] = max(last.get(w, ko), ko)
    done = gameclock.week_done(schedule, now)     # every game final, confirmed (gameclock.state)
    started = [w for w, ko in first.items() if gameclock.kicked_off(ko, now) and not done[w]]
    if started:
        return max(started), True
    return last_finished_week(schedule, now), False


LIVE_LINES_AGE = 120   # seconds: Sleeper's stat lines for the week under way, refetched every build
GAME_STATUS_MAX_AGE = 300   # seconds: Sleeper's schedule feed (confirmed final, gameclock): at most one call a build


def live_lines(f: Fetcher, season: int, week: int) -> dict:
    """Sleeper's weekly stat lines for the week under way ({pid: stats}); the nflverse box score lags a day."""
    rows = f.sleeper_root_cached(f"/stats/nfl/{season}/{week}?season_type=regular", LIVE_LINES_AGE)
    return {r["player_id"]: r.get("stats") or {} for r in rows if r.get("player_id")}


def live_wrap_inputs(inputs: Inputs, f: Fetcher, schedule: list[dict], now: datetime) -> None:
    """The live Wrap's inputs, for a week under way (wrap_week): Sleeper's stat lines and the matchup
    odds the ledger froze before the first lock. Each fails softly into inputs.warnings."""
    wk, season = inputs.week, inputs.season
    live_wk, live_now = wrap_week([g for g in schedule if str(g.get("season")) == str(season)], now)
    if not (live_now and live_wk == wk):
        return
    inputs.wrap_live_week = wk
    t0 = time.monotonic()
    try:
        inputs.live_lines = live_lines(f, season, wk)
        f.refreshed["Sleeper stat lines"] = {"fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    except Exception as e:  # noqa: BLE001  (points still come from the matchup; no stat lines)
        inputs.warnings.append(f"This week's stat lines unavailable ({type(e).__name__}); the Wrap shows points only")
    try:
        import ledger
        ld = os.environ.get("LEDGER_DIR")
        rec = ledger.load(Path(ld), season, wk) if ld and Path(ld).is_dir() else None
        dec = (rec or {}).get("decisions") or {}
        first_ko = min(kickoff_utc(g) for g in schedule if str(g.get("season")) == str(season) and int(g["week"]) == wk)
        pub = dec.get("published_at")
        # Published before the first lock, or it isn't what we showed before kickoff.
        inputs.pregame_matchup = dec.get("matchup") if pub and datetime.strptime(
            pub, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) < first_ko else None
        # Every roster's own (board parity row 6): the ledger's frozen snapshot of every game, else the store a
        # pre-kickoff build kept beside .cache/boards (main: wrap_live.keep_pregame). Read only, point-in-time.
        import wrap_live as WL
        by = WL.pregame_from_ledger(rec, first_ko) or WL.read_pregame(LB.pregame_dir(), season, wk, first_ko)
        inputs.pregame_matchups = by      # league_boards.team_inputs hands each team its own
        if inputs.pregame_matchup is None:
            inputs.pregame_matchup = by.get(inputs.roster_id)
    except Exception as e:  # noqa: BLE001
        inputs.warnings.append(f"Pre-kickoff matchup odds unreadable ({type(e).__name__})")
    print(f"live wrap inputs: {time.monotonic() - t0:.1f}s")


def league_claims(f: Fetcher, league_id: str, current_season: int) -> tuple[list[dict], list[dict]]:
    """Winning waiver claims for this league and its previous seasons, plus
    this season's full transaction list. Past seasons are cached for 30 days."""
    claims, current_tx = [], []
    lid = league_id
    while lid and lid != "0":
        info = f.sleeper_cached(f"/league/{lid}", 30 * 86400) if lid != league_id else f.sleeper(f"/league/{lid}")
        season = int(info["season"])
        drafted = set()   # players picked in that season's league draft (go_for_it.all_in_record counts the rest)
        try:
            if info.get("draft_id"):
                drafted = {str(p.get("player_id")) for p in
                           f.sleeper_cached(f"/draft/{info['draft_id']}/picks", 7 * 86400) or []}
        except Exception:  # noqa: BLE001  (no draft list: every claim counts as undrafted)
            drafted = set()
        for w in range(1, 19):
            path = f"/league/{lid}/transactions/{w}"
            tx = f.sleeper(path) if season == current_season else f.sleeper_cached(path, 30 * 86400)
            if season == current_season:
                current_tx.extend(tx)
            for t in tx:
                if t["type"] == "waiver" and t["status"] == "complete" and t.get("adds"):
                    for pid, rid in t["adds"].items():
                        claims.append({"season": season, "leg": t.get("leg") or w, "player_id": pid,
                                       "roster_id": rid, "bid": (t.get("settings") or {}).get("waiver_bid", 0) or 0,
                                       "processed": t.get("status_updated") or 0,
                                       "drafted": str(pid) in drafted})
        lid = info.get("previous_league_id")
    return claims, current_tx


def optional(fn, *args, warnings: list | None = None, label: str = ""):
    """Snap counts and injury reports improve the board but aren't essential."""
    try:
        return fn(*args)
    except Exception as e:  # noqa: BLE001
        if warnings is not None:
            warnings.append(f"{label} unavailable ({type(e).__name__}); the board was built without it")
        return []


def playoff_matchups(inputs: Inputs, f, league_id: str) -> None:
    """Playoff weeks: Sleeper's brackets (fresh each build: two small files), and this week's
    matchup_ids from them (bracket.apply), so a bye shows no opponent and a placeholder pair from
    the regular schedule is never the opponent. A failure warns and keeps Sleeper's matchups."""
    import bracket
    st = (inputs.league or {}).get("settings") or {}
    if bracket.round_of(inputs.week, st) is None:
        return
    try:
        inputs.brackets = {k: f.sleeper(f"/league/{league_id}/{k}_bracket") or [] for k in bracket.KINDS}
        final = bracket.round_of(inputs.week, st) != 1 or \
            bracket.first_round_final(inputs.matchups, inputs.brackets, st)
        inputs.matchups, note = bracket.apply(inputs.matchups, inputs.brackets, inputs.week, st)
        if not final:
            inputs.brackets = {}     # a projection: no bye, game or stakes read from it
        if note:
            inputs.warnings.append(note)
    except Exception as e:  # noqa: BLE001
        inputs.warnings.append(f"Playoff brackets unavailable ({type(e).__name__}); opponents as Sleeper's matchups have them")


def gather(week: int | None = None, replay: int | None = None, config_path: Path | None = None,
           fetcher: Fetcher | None = None) -> Inputs:
    cfg = json.loads((config_path or ROOT / "config.json").read_text())
    f = fetcher or Fetcher()
    league_id, roster_id = cfg["league_id"], int(cfg["roster_id"])

    f.sleeper("/state/nfl")  # records Sleeper refresh time; week comes from the schedule
    league = f.sleeper(f"/league/{league_id}")
    season = int(league["season"])
    users = {u["user_id"]: u for u in f.sleeper(f"/league/{league_id}/users")}
    rosters = f.sleeper(f"/league/{league_id}/rosters")
    roster = next(r for r in rosters if r["roster_id"] == roster_id)
    owner = users.get(roster.get("owner_id"), {})
    roster_name = (owner.get("metadata") or {}).get("team_name") or owner.get("display_name") or f"Roster {roster_id}"

    schedule_all = f.schedule_all()
    schedule = [g for g in schedule_all if g["season"] == str(season)]
    if not schedule:
        raise SystemExit(f"nflverse has no {season} schedule yet")
    now = datetime.now(timezone.utc)
    # Confirmed final (gameclock.state): Sleeper's schedule feed, one small call a build (5-minute cache),
    # stamped on the schedule rows before the week is picked. A failed or unreadable feed leaves every game
    # on the clock rule; the board warns for any game it then calls final by the clock.
    game_status = None if replay else game_feed(f, season, schedule_all)

    if replay:
        wk = replay
        m = next(x for x in f.sleeper(f"/league/{league_id}/matchups/{wk}") if x["roster_id"] == roster_id)
        players, starters, reserve = m["players"], m["starters"], []
        injury_source = "nflverse"
        # Pretend it's just before that week's first kickoff.
        now = min(kickoff_utc(g) for g in schedule if int(g["week"]) == wk) - timedelta(hours=1)
    else:
        wk = week or pick_week(schedule, now)
        players, starters = roster["players"] or [], roster["starters"] or []
        reserve = roster.get("reserve") or []
        injury_source = "sleeper"

    warnings: list[str] = []
    pw = f.player_weeks(season)
    if not pw:
        raise SystemExit(f"nflverse has no {season} player stats yet")
    # Past seasons only sharpen the fits: skip one that fails rather than stop.
    history = {}
    for yr in range(FIRST_SEASON, season):
        try:
            history[yr] = {"player_weeks": f.player_weeks(yr, season), "team_weeks": f.team_weeks(yr, season),
                           "snaps": optional(f.snaps, yr, season), "injuries": optional(f.injuries, yr, season)}
        except Exception as e:  # noqa: BLE001
            warnings.append(f"{yr} history skipped: {type(e).__name__}")
    if not replay:
        # Sleeper's injury statuses as of now (team news, game-day inactives): /players/nfl is
        # fetched once a day, this week's projection files on every build.
        try:
            import actuals
            f.status_overlay = actuals.live_statuses(f, season, wk)
            f.refreshed["Sleeper injury statuses"] = {"fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Live Sleeper statuses unavailable ({type(e).__name__}); using the daily player file")
    snaps = optional(f.snaps, season, warnings=warnings, label="nflverse snap counts")
    injuries = optional(f.injuries, season, warnings=warnings, label="nflverse injury reports")
    inputs = Inputs(
        season=season, week=wk, league=league, roster_name=roster_name, roster_id=roster_id,
        roster_players=list(dict.fromkeys(players + reserve)), starters=starters, reserve=reserve,
        sleeper_players=f.sleeper_players(), player_weeks=pw, team_weeks=f.team_weeks(season),
        snaps=snaps, injuries=injuries, schedule=schedule_all,
        injury_source=injury_source, now=now, history=history, warnings=warnings,
        id_map=optional(f.id_map, warnings=warnings, label="player ID map") or {},
        users=list(users.values()), game_status=game_status,
    )
    if not replay:
        try:
            claims, tx = league_claims(f, league_id, season)
            inputs.waiver = {"rosters": rosters, "users": list(users.values()), "transactions": tx, "history": claims}
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Waiver history unavailable: {type(e).__name__}")
    if not replay:
        # The prediction ledger (LEDGER_DIR; CI checks the private ledger repo out next to the repo): a
        # player whose game has kicked off shows the projection published before kickoff.
        try:
            import ledger
            inputs.published = ledger.pregame_entries(os.environ.get("LEDGER_DIR"), season, wk)
        except Exception as e:  # noqa: BLE001  (then a point-in-time recomputation)
            warnings.append(f"Prediction ledger unreadable ({type(e).__name__})")
        try:  # CI couldn't check the private ledger out (no LEDGER_TOKEN, unreachable): nothing is recorded
            note = ledger.unrecorded_warning()
            if note:
                warnings.append(note)
        except Exception:  # noqa: BLE001
            pass
        import features
        inputs.signals = features.live_signals(f, players=inputs.sleeper_players, season=season, week=wk)
        # The play-caller list (scripts/caller_changes.py): the New play caller alert and its dated copy in the
        # ledger's signals. Fetched at most once a day into its own cache folder; a failure only warns.
        import caller_changes as CCH
        inputs.callers = CCH.gather(f, season, inputs.signals, warnings)
        try:
            inputs.matchups = f.sleeper(f"/league/{league_id}/matchups/{wk}")
            playoff_matchups(inputs, f, league_id)
            # Every regular-season week's pairings, for the league playoff odds
            # (finished weeks change rarely: cached for an hour).
            last_reg = int(league.get("settings", {}).get("playoff_week_start") or 15) - 1
            inputs.matchups_by_week = {w: (inputs.matchups if w == wk else
                                           f.sleeper_cached(f"/league/{league_id}/matchups/{w}", 3600))
                                       for w in range(1, last_reg + 1)}
            # Playoff weeks so far (bracket odds: this week's points scored, and an earlier week's
            # points while Sleeper hasn't processed its bracket games yet).
            for w in range(last_reg + 1, wk + 1):
                inputs.matchups_by_week[w] = inputs.matchups if w == wk else \
                    f.sleeper_cached(f"/league/{league_id}/matchups/{w}", 3600)
            inputs.rosters = rosters
            # Keepers: this season's draft and every finished week's points (cached).
            import actuals
            import keepers
            picks = f.sleeper_cached(f"/draft/{league['draft_id']}/picks", 7 * 86400) if league.get("draft_id") else []
            inputs.prior_lines = {w: actuals.week_stats(f, season, w, final=True) for w in range(1, wk)}
            inputs.keeper_inputs = {"picks": picks, "season_points": keepers.season_points(
                inputs.prior_lines, league["scoring_settings"], f.sleeper_players())}
            try:   # the experts' keeper price (scripts/adp.py): next season's list, one read a SAST day,
                # fast builds read the cache; display only. A failure is a warning, never a failed build.
                import adp as ADP
                res = ADP.live(season + 1, now, cache_dir=f.cache_dir / "adp", fast=os.environ.get("FAST_BUILD") == "1",
                               id_rows=(ADP._id_rows(f.cache_dir / "db_playerids.csv")
                                        if (f.cache_dir / "db_playerids.csv").exists() else []),
                               players=inputs.sleeper_players)
                inputs.keeper_inputs["adp"] = res
                if res.get("warning"):
                    warnings.append(res["warning"])
                if ADP.signal(res) and inputs.signals is not None:
                    inputs.signals["adp"] = ADP.signal(res)
            except Exception as e:  # noqa: BLE001
                warnings.append(f"Experts' keeper prices couldn't be read today ({type(e).__name__})")
            # Prospect inputs for rookies and second-year players (keepers.prospect_project):
            # draft capital and this season's team scoring.
            keepers.set_prospect_inputs(keepers.draft_by_sleeper(f.cache_dir / "db_playerids.csv"),
                                        keepers.team_offense(f.cache_dir / "games.csv", season),
                                        # games played so far on a full season's count: the team's games
                                        # through the weeks season_points reads (1..wk-1)
                                        keepers.team_games(f.cache_dir / "games.csv", season, wk - 1))
            for r in rosters:
                u = users.get(r.get("owner_id"), {})
                inputs.team_names[r["roster_id"]] = (u.get("metadata") or {}).get("team_name") or u.get("display_name")
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Sleeper matchups unavailable ({type(e).__name__})")
        nxt = None
        try:   # a finished league that Sleeper has renewed (scripts/season_state.py reads it off-season)
            import keepers
            nxt = keepers.successor_league(f, league, roster.get("owner_id"))
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Next season's Sleeper league not checked ({type(e).__name__})")
        try:  # Trades tab: every season's drafts, trades, rosters and traded picks (cached)
            import trades
            inputs.trade_inputs = trades.gather_inputs(f, league_id, season)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Trade history unavailable ({type(e).__name__}: {e})")
        offseason(inputs, f, league, nxt, schedule_all, warnings)
    try:
        import matrix
        inputs.matrix = matrix.Universe(f, season, league)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Decision matrix data unavailable ({type(e).__name__}); using the volume model alone")
    if inputs.matrix is not None and not replay and os.environ.get("FAST_BUILD") != "1":
        try:   # played outdoor games the schedule left without wind: Open-Meteo's archive (scripts/game_wx.py);
            # never on team-news builds (time before kickoff is short; the games are 6+ days old, nothing waits)
            import game_wx
            res = game_wx.refresh(inputs.matrix.schedule, season)
            if res.get("error"):
                warnings.append(f"Game weather fill stopped ({res['error'][:80]}); the next build tries again")
        except Exception as e:  # noqa: BLE001  (the rows then carry the flagged default)
            warnings.append(f"Game weather fill unavailable ({type(e).__name__})")
    if inputs.matrix is not None and inputs.keeper_inputs:
        try:   # prospects' opportunity share (keepers.prospect_features), from nflverse weekly stats
            import keepers
            import own_model
            hist_ = own_model.history_for(inputs.matrix)
            keepers.set_prospect_usage(hist_, inputs.matrix.id_map, season)
            if getattr(inputs, "season_state", None):      # off-season: next season's context (D5)
                import season_state
                season_state.set_offseason_prospects(keepers, hist_, inputs.matrix.id_map, season,
                                                     inputs.sleeper_players)
        except Exception as e:  # noqa: BLE001  (the prospect model then reads 0, as for a player without games)
            warnings.append(f"Prospect usage unavailable ({type(e).__name__})")
    # The Wrap's week: from this week's first kickoff, this week (wrap_live.py, built with the board).
    if not replay:
        live_wrap_inputs(inputs, f, schedule, now)
    # Weekly wrap for the last finished week (cached a day; experiments take ~2 minutes).
    done = last_finished_week(schedule, now)
    if not replay and inputs.matrix is not None and done and done >= 2:
        try:
            import wrap
            # The private ledger repo's branch, checked out next to the repo by CI (LEDGER_DIR): grading uses
            # what was published, and challenger decisions are logged there.
            ledger_dir = os.environ.get("LEDGER_DIR")
            ledger_dir = ledger_dir if ledger_dir and Path(ledger_dir).is_dir() else None
            last_ko = max(kickoff_utc(g) for g in schedule if int(g["week"]) == done)
            wrap_args = dict(ledger_dir=ledger_dir,
                             settled_after=(last_ko + timedelta(days=wrap.SETTLED_DAYS)).timestamp(),
                             any_age=os.environ.get("FAST_BUILD") == "1")
            inputs.wrap = wrap.build(inputs.matrix, f, league_id, roster_id, inputs.sleeper_players,
                                     league["scoring_settings"], season, done, **wrap_args)
            # Every other team's part of the wrap: added after the owner's board is written
            # (scripts/league_boards.py), from the same cache.
            inputs.wrap_fn = lambda: wrap.build(inputs.matrix, f, league_id, roster_id, inputs.sleeper_players,
                                                league["scoring_settings"], season, done,
                                                all_rosters=[r["roster_id"] for r in rosters], **wrap_args)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Weekly wrap unavailable ({type(e).__name__}: {e})")
    inputs.refreshed = f.refreshed
    return inputs


def wx_signals(schedule: list, season: int, week: int, signals: dict | None, now=None, log=print) -> dict | None:
    """The week's served kickoff-hour forecasts into this build's signals (`wx`, game_wx.served_forecasts), for the
    ledger. A game to come with no forecast is named in the build log, never on the page (the rain input reads no
    rain there). A failure only logs."""
    try:
        import game_wx as WX
        rec = WX.served_forecasts([g for g in schedule if str(g.get("season")) == str(season)
                                    and str(g.get("week")) == str(week)], now=now)
        if rec["missing"]:
            log(f"WARNING: no weather forecast for {len(rec['missing'])} game(s) to come "
                f"({', '.join(rec['missing'])}): the WR/TE rain input reads no rain there")
        if signals is not None and (rec["games"] or rec["missing"]):
            signals["wx"] = rec
        return rec
    except Exception as e:  # noqa: BLE001
        log(f"WARNING: weather forecast log skipped ({type(e).__name__}: {e})")
        return None


def write_signals(path: Path, board: dict, signals: dict | None) -> None:
    """data/signals.json: this build's live ECR, trending adds, Sleeper news state, the play-caller list's
    dated copy (caller_changes.record) and the experts' keeper prices when this build fetched them (adp.signal)
    (not committed; the ledger step reads it)."""
    s = signals or {}
    if not (s.get("ecr") or s.get("trending") or s.get("news") or s.get("news_text") or s.get("callers")
            or s.get("wx") or s.get("lines") or s.get("adp")):
        return
    keep = ("experts_date", "experts_fetched_at", "ecr", "trending", "trending_fetched_at", "news", "news_fetched_at",
            "news_text", "callers", "wx", "lines", "lines_at", "adp")
    path.write_text(json.dumps({"season": board.get("season"), "week": board.get("week"),
                                **{k: s.get(k) for k in keep}}, separators=(",", ":")))


def wide_rows(ctx, inputs, board: dict, out_dir: Path):
    """The wide ledger's collector (ledger_wide.Collector), written to data/ledger_wide.json; None if it
    fails (the build carries on: the ledger then records the owner's board alone)."""
    path = out_dir / LW.LEDGER_WIDE
    try:
        t = time.monotonic()
        w = LW.Collector(ctx, inputs, board, prior_ids=LW.prior_ids(os.environ.get("LEDGER_DIR"), inputs.season,
                                                                    inputs.week),
                         store=LW.pregame_store(inputs.season, inputs.week),
                         prior_claims=LW.prior_claims(os.environ.get("LEDGER_DIR"), inputs.season, inputs.week))
        w.write(path)
        print(f"wide ledger rows: {len(w.rows)} players ({time.monotonic() - t:.1f}s)")
        return w
    except Exception as e:  # noqa: BLE001
        print(f"wide ledger rows skipped: {type(e).__name__}: {e}")
        try:
            path.unlink()      # never a stale week's rows
        except OSError:
            pass
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int)
    ap.add_argument("--replay", type=int, help="replay a past week with pre-kickoff data")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--others-budget", type=float,
                    help="seconds for the other teams' boards (default: OTHER_TEAMS_BUDGET, else "
                         "league_boards.FULL_BUDGET on every build); 0 builds the owner's only")
    # Two publishes (owner, 29 Dec 2026: "Two publishes (Recommended)"): CI's build step runs --owner-only and deploys;
    # .github/workflows/others.yml then runs --others-only on that run's data cache and deploys the site again.
    split = ap.add_mutually_exclusive_group()
    split.add_argument("--owner-only", action="store_true",
                       help="the owner's board and everything it writes, on the shared path (all_teams), no other team")
    split.add_argument("--others-only", action="store_true",
                       help="the 11 other boards (data/boards, teams.json, .cache/boards) from the cache; never writes "
                            "the owner's board, the ledger's copy, signals or usage; exits 0 whatever fails")
    args = ap.parse_args()
    if args.others_only:
        return others_only(args)
    t0 = time.monotonic()
    inputs = gather(week=args.week, replay=args.replay)
    t_gather = time.monotonic() - t0
    out = args.out or ROOT / "data" / ("board.json" if not args.replay else f"replay_week{args.replay}.json")
    others = 0.0 if args.replay or args.owner_only else (
        args.others_budget if args.others_budget is not None else LB.budget())
    others = others if LB.rosters_of(inputs) else 0.0
    # 1. The owner's board, first and complete (owner, 30 Nov). With other teams to follow, the
    #    league odds simulation also keeps every team's swing (same draws, same owner numbers).
    if not args.replay:     # team usage: one shared file, data/usage.json (scripts/team_usage.py); a failure only warns
        import team_usage
        out.parent.mkdir(parents=True, exist_ok=True)
        # Each team's own last game: Sleeper's stat lines (the cached weekly call) where nflverse lags (owner, 26 Dec)
        w = team_usage.write(inputs, out.parent / "usage.json", fetch_rows=lambda wk: Fetcher().sleeper_root_cached(
            f"/stats/nfl/{inputs.season}/{wk}?season_type=regular", LIVE_LINES_AGE))
        if w:
            inputs.warnings.append(w)
    base_warnings = list(inputs.warnings)
    # The season guard (owner, 25 Dec 2026, "Watch and tell"; scripts/season_guard.py): on a fire, one line
    # pointing to the Wrap, on the OWNER's board only: added after the other teams' snapshot above. It only tells.
    # It reads season_guard.state_path() (.cache/season_guard.json in CI, taken from blend-train by board.yml);
    # a missing or broken state is a build-log note, never a page line and never a failed build.
    try:
        import season_guard
        inputs.warnings.extend(season_guard.owner_warnings(inputs.season))
    except Exception as e:  # noqa: BLE001
        print(f"season guard (build log only): not evaluated ({type(e).__name__})")
    # --owner-only keeps the shared path (row 18): the owner's league odds read the same draws as when the others
    # followed in this step, so his board's bytes don't change.
    inputs.all_teams = others > 0 or (args.owner_only and bool(LB.rosters_of(inputs)))
    n_ctx = len(inputs.warnings)
    ctx = Ctx(inputs)
    # Raised while building the shared Ctx: league-wide, so on every board (board parity row 13); the owner's
    # roster-only lines (from his board's build below) stay his, and so does the season guard's (taken before).
    base_warnings.extend(w for w in inputs.warnings[n_ctx:] if w not in base_warnings)
    # The owner's wrap without every other team's part (board parity row 10); the league's is kept for the others.
    league_wrap, inputs.wrap = inputs.wrap, wrap_for(inputs.wrap, inputs.roster_id)
    board = board_with_clock(inputs, ctx)
    inputs.wrap = league_wrap
    out.parent.mkdir(parents=True, exist_ok=True)
    # Published: no weights or factor contributions (owner, 5 Dec 2026; display.public_board). The
    # ledger's copy beside it keeps them for grading and is never deployed (board.yml copies only
    # board.json, boards/ and teams.json to the site).
    out.write_text(json.dumps(public_board(board), indent=1))   # team codes as the page shows them
    if not args.replay:
        (out.parent / LEDGER_BOARD).write_text(json.dumps(page_board(board), indent=1))
        try:    # every roster's pre-kickoff win chance, for the Wrap when the ledger can't be read (row 6)
            import wrap_live as WL
            WL.keep_pregame(board, LB.pregame_dir(), inputs.now or datetime.now(timezone.utc))
        except Exception as e:  # noqa: BLE001 - display only
            print(f"pre-kickoff win chances not kept ({type(e).__name__}: {e})")
    t_owner = time.monotonic() - t0
    if getattr(ctx, "blend_summary", None):      # the model blend's counts and cost (build log only)
        print(f"model blend: {json.dumps(ctx.blend_summary, default=str)}")
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}: "
          f"Week {board['week']}, {len(board['players'])} players "
          f"(data {t_gather:.0f}s, owner's board {t_owner - t_gather:.0f}s)")
    if args.replay:
        return
    if getattr(inputs, "signals", None) is not None:
        # after the rows are made (features.game_weather logs each forecast it serves): the week's forecasts
        wx_signals(inputs.schedule, inputs.season, board.get("week"), inputs.signals)
        try:   # the book's look-ahead lines this build read (ledger_wide.lookahead_lines; ledger signals "lines")
            inputs.signals["lines"] = LW.lookahead_lines(ctx.cur.games, board.get("week"),
                                                          inputs.now or datetime.now(timezone.utc))
            inputs.signals["lines_at"] = board.get("generated_at")
        except Exception as e:  # noqa: BLE001
            print(f"look-ahead lines not logged: {type(e).__name__}: {e}")
    write_signals(out.parent / "signals.json", board, getattr(inputs, "signals", None))   # for the ledger
    # The wide ledger's rows (scripts/ledger_wide.py): every rostered player and the owner's board's free
    # agents, from the values the owner's board just used; written now, so the ledger has them even if the
    # other teams' boards fail, and again below with the free agents their boards show.
    wide = wide_rows(ctx, inputs, board, out.parent)
    boards_dir = out.parent / "boards"
    # 2. Every other league member's board: best effort, never fails the build.
    status = {}
    try:
        LB.write_board(board, inputs.roster_id, boards_dir, LB.STORE)
        if args.owner_only:     # the others follow in their own run (others.yml); until then they keep their last board
            status = {r["roster_id"]: {"built": False, "reason": LB.QUEUED}
                      for r in LB.rosters_of(inputs) if r["roster_id"] != inputs.roster_id}
        else:
            status = LB.build_others(inputs, ctx, boards_dir, inputs.roster_id, base_warnings, others,
                                      build=board_with_clock,
                                      on_board=(lambda rid, b: wide.add_board(b)) if wide is not None else None)
    except Exception as e:  # noqa: BLE001
        print(f"other teams' boards skipped: {type(e).__name__}: {e}")
    if wide is not None and status and not args.owner_only:
        try:
            wide.write(out.parent / LW.LEDGER_WIDE)
        except Exception as e:  # noqa: BLE001
            print(f"wide ledger rows not rewritten: {type(e).__name__}: {e}")
    try:
        idx = LB.teams_index(inputs, inputs.roster_id, status, boards_dir)
        (out.parent / "teams.json").write_text(json.dumps(idx, indent=1))
        built = sum(1 for s in status.values() if s.get("built"))
        print(f"other teams: {built} of {len(idx['teams']) - 1} built in {time.monotonic() - t0 - t_owner:.0f}s "
              f"(budget {others:.0f}s); {sum(1 for t in idx['teams'] if t.get('stale'))} kept their last board")
    except Exception as e:  # noqa: BLE001
        print(f"teams.json not written: {type(e).__name__}: {e}")



def others_wide(ctx, inputs, owner_id, out_dir: Path):
    """The second build's wide-ledger collector (ledger_wide.Collector with owner_board=False): what the other boards add
    (their shown free agents with rows, plan counts, each team's start/sit call and slot, K/DEF priced weeks, FAAB, derive
    tables and drops, per-team weights), for `ledger.py update-others` (owner, 30 Dec 2026: "Record them in the second
    build (Recommended)"). The owner's rows, rostered base rows and earlier entries are the owner's step's doc. Any old
    file is removed first (never a stale week's rows); None if the collector can't start."""
    path = out_dir / LW.LEDGER_WIDE_OTHERS
    try:
        path.unlink()
    except OSError:
        pass
    try:
        return LW.Collector(ctx, inputs, {"team": {"roster_id": owner_id}}, owner_board=False,
                            store=LW.pregame_store(inputs.season, inputs.week))
    except Exception as e:  # noqa: BLE001  (the ledger never fails the second build)
        print(f"others' wide ledger rows skipped: {type(e).__name__}: {e}")
        return None


def write_others_wide(wide, owner_id, out_dir: Path, now: datetime | None = None) -> None:
    """Write the second build's doc (Collector.doc plus weights, "source": "others", the owner's roster id), stamped at
    write time (after every board: a row whose kickoff has passed by then is never recorded). Nothing when no board
    was added; any failure leaves no file."""
    path = out_dir / LW.LEDGER_WIDE_OTHERS
    if wide is None or not wide.boards_n:
        return
    try:
        from sources import iso
        wide.generated_at = iso(now or datetime.now(timezone.utc))
        doc = wide.doc()
        if getattr(wide, "weights", None):
            doc["weights"] = wide.weights
        doc.update(source=LW.OTHERS_SOURCE, owner_roster_id=owner_id, boards=wide.boards_n)
        path.write_text(json.dumps(doc, separators=(",", ":")))
        print(f"others' wide ledger rows: {len(doc['rows'])} players from {wide.boards_n} boards")
    except Exception as e:  # noqa: BLE001
        print(f"others' wide ledger rows not written: {type(e).__name__}: {e}")
        try:
            path.unlink()
        except OSError:
            pass


def wrap_for(wrap: dict | None, roster_id) -> dict | None:
    """The owner's wrap through wrap.for_roster like every other team's (board parity row 10)."""
    if not wrap:
        return wrap
    import wrap as W
    return W.for_roster(wrap, roster_id, roster_id)


def others_only(args) -> None:
    """The second publish's build (.github/workflows/others.yml, after the owner's deploy): rebuild the shared Ctx from
    the cache the owner's run left, then the other 11 boards into data/boards, .cache/boards and data/teams.json.
    Never writes data/board.json, data/ledger_board.json, signals, usage or the owner's wide ledger (the owner's step
    published those), never the owner's data/boards file; writes the other boards' wide rows to
    data/ledger_wide_others.json (others_wide; `ledger.py update-others` folds them in). Exits 0 whatever fails: the
    owner's board is already live, and a team not built keeps its last good board with the reason in teams.json."""
    t0 = time.monotonic()
    out = args.out or ROOT / "data" / "board.json"
    boards_dir = out.parent / "boards"
    try:
        (out.parent / LW.LEDGER_WIDE_OTHERS).unlink()     # never a stale run's rows, whatever fails below
    except OSError:
        pass
    try:
        inputs = gather(week=args.week)
        owner_id = inputs.roster_id
        if not LB.rosters_of(inputs):
            print("others-only: no league rosters, nothing to build")
            return
        # Every board's warnings start from the same list as the owner's step's snapshot (before the season guard,
        # which stays on the owner's board only).
        base_warnings = list(inputs.warnings)
        inputs.all_teams = True
        ctx = Ctx(inputs)
        base_warnings.extend(w for w in inputs.warnings[len(base_warnings):] if w not in base_warnings)   # row 13
        t_ctx = time.monotonic() - t0
        seconds = args.others_budget if args.others_budget is not None else LB.budget()
        wide = others_wide(ctx, inputs, owner_id, out.parent)
        status = LB.build_others(inputs, ctx, boards_dir, owner_id, base_warnings, seconds, build=board_with_clock,
                                  on_board=(lambda rid, b: wide.add_board(b)) if wide is not None else None)
        write_others_wide(wide, owner_id, out.parent, now=getattr(inputs, "now", None))
        idx = LB.teams_index(inputs, owner_id, status, boards_dir)
        (out.parent / "teams.json").write_text(json.dumps(idx, indent=1))
        built = sum(1 for s in status.values() if s.get("built"))
        print(f"others-only: {built} of {len(status)} built; data and Ctx {t_ctx:.0f}s, boards "
              f"{time.monotonic() - t0 - t_ctx:.0f}s (budget {seconds:.0f}s); "
              f"{sum(1 for t in idx['teams'] if t.get('stale'))} kept their last board")
    except Exception as e:  # noqa: BLE001 - the owner's board is already published; this never fails the run
        print(f"others-only: stopped ({type(e).__name__}: {e}); every other team keeps its last good board")


if __name__ == "__main__":
    main()
