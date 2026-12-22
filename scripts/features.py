"""Point-in-time features from free sources, for the decision matrix.

Every builder answers "what was known before week W kicked off": it only
reads games from earlier weeks (or earlier seasons), the depth chart as it
stood before kickoff, and that week's pre-game injury report.

Sources (all free, no keys):
  - nflverse play-by-play: coach/team pass rate over expected (neutral
    situations), red-zone and goal-line opportunities
  - ffopportunity: expected fantasy points from usage (xFP)
  - nflverse depth charts: depth rank at the player's position
  - nflverse injury reports 2020+: chance of playing by status and practice
  - nflverse schedule: rest days, roof, wind and temperature
  - Sleeper: its own weekly projections (a strong, free prior)
  - Open-Meteo: wind/rain forecast for upcoming outdoor games (live only)
"""
from __future__ import annotations

import csv
import io
import json
import time
from collections import defaultdict
from datetime import datetime, timezone

import status as AV
from sources import NFLVERSE, Fetcher, _get, kickoff_utc, num

XFP_URL = "https://github.com/ffverse/ffopportunity/releases/download/latest-data/ep_weekly_{season}.csv"


def _age(season: int, current: int) -> float:
    return 3 * 3600 if season >= current else 30 * 86400


# ---------------------------------------------------------------------------
# Play-by-play aggregates (compact: the raw file is ~60 MB a season)
# ---------------------------------------------------------------------------
I10_KEYS = ("c10", "t10", "team_c10", "team_t10")


def inside10(yardline, receiver: str | None, rusher: str | None) -> tuple[str, str] | None:
    """A play inside the 10 as (kind, player): ("t10", receiver) for a target, ("c10", rusher) for a carry (a
    scramble is its runner's carry), None outside the 10 or with nobody credited. The play filter is
    pbp_aggregates' (pass or rush, regular season, no two-point try). reports/research_rz_weight.md."""
    rec = receiver if receiver not in (None, "", "NA") else None
    rus = rusher if rusher not in (None, "", "NA") else None
    if yardline is None or yardline > 10 or not (rec or rus):
        return None
    return ("t10", rec) if rec else ("c10", rus)


def pbp_aggregates(f: Fetcher, season: int, current: int, need_i10: bool = False) -> dict:
    """Per team-week: neutral-situation pass rate over expected (sum, plays).
    Per player-week: red-zone and goal-line opportunities; per team-week totals. Also carries and targets
    inside the 10 per player-week and team-week (I10_KEYS; matrix.inside10_share): a cache written before they
    existed lacks them and is read as it is unless need_i10 (own_model.RZ10_POS on), which refetches it."""
    cache = f.cache_dir / f"pbp_agg_{season}.json"
    if cache.exists() and time.time() - cache.stat().st_mtime < _age(season, current):
        got = json.loads(cache.read_text())
        if not need_i10 or all(k in got for k in I10_KEYS):
            return got
    body, _ = _get(f"{NFLVERSE}/pbp/play_by_play_{season}.csv")
    reader = csv.reader(io.StringIO(body.decode("utf-8")))
    head = next(reader)
    ix = {k: head.index(k) for k in ("season_type", "week", "posteam", "yardline_100", "half_seconds_remaining",
                                     "down", "wp", "pass_oe", "receiver_player_id", "rusher_player_id",
                                     "pass", "rush", "two_point_attempt")}
    proe = defaultdict(lambda: [0.0, 0])
    rz, gl, team_rz = defaultdict(int), defaultdict(int), defaultdict(int)
    i10 = {k: defaultdict(int) for k in I10_KEYS}
    for row in reader:
        if row[ix["season_type"]] != "REG" or not row[ix["posteam"]]:
            continue
        team, wk = row[ix["posteam"]], row[ix["week"]]
        is_play = row[ix["pass"]] == "1" or row[ix["rush"]] == "1"
        if not is_play or row[ix["two_point_attempt"]] == "1":
            continue
        # Neutral situations: early downs, win prob 20-80%, outside the last 2 min of a half.
        wp, down, secs = num(row[ix["wp"]], None), row[ix["down"]], num(row[ix["half_seconds_remaining"]], 0)
        if wp is not None and 0.2 <= wp <= 0.8 and down in ("1", "2") and secs > 120 and row[ix["pass_oe"]] not in ("", "NA"):
            p = proe[f"{team}|{wk}"]
            p[0] += num(row[ix["pass_oe"]]); p[1] += 1
        yl = num(row[ix["yardline_100"]], 99)
        hit = inside10(yl, row[ix["receiver_player_id"]], row[ix["rusher_player_id"]])
        if hit:
            i10[hit[0]][f"{hit[1]}|{wk}"] += 1
            i10["team_" + hit[0]][f"{team}|{wk}"] += 1
        if yl <= 20:
            who = row[ix["receiver_player_id"]] or row[ix["rusher_player_id"]]
            team_rz[f"{team}|{wk}"] += 1
            if who and who != "NA":
                rz[f"{who}|{wk}"] += 1
                if yl <= 5:
                    gl[f"{who}|{wk}"] += 1
    out = {"proe": {k: v for k, v in proe.items()}, "rz": dict(rz), "gl": dict(gl), "team_rz": dict(team_rz),
           **{k: dict(v) for k, v in i10.items()}}
    cache.write_text(json.dumps(out))
    return out


def xfp(f: Fetcher, season: int, current: int) -> dict[str, float]:
    """Expected fantasy points per player-week ("gsis|week")."""
    try:
        rows = f._csv(None, XFP_URL.format(season=season), max_age=_age(season, current),
                      keep=("week", "player_id", "total_fantasy_points_exp"))
    except Exception:  # noqa: BLE001 - optional source
        return {}
    return {f"{r['player_id']}|{r['week']}": num(r["total_fantasy_points_exp"]) for r in rows if r["player_id"]}


class DepthCharts:
    """Depth rank at the player's position as it stood before kickoff."""

    def __init__(self, f: Fetcher | None, season: int, current: int, rows: list[dict] | None = None):
        self.by_player = defaultdict(list)   # gsis -> [(time or week, rank)]
        if rows is None:
            try:
                rows = f._csv(None, f"{NFLVERSE}/depth_charts/depth_charts_{season}.csv", max_age=_age(season, current))
            except Exception:  # noqa: BLE001
                rows = []
        for r in rows:
            if "dt" in r and r.get("dt"):          # 2026+: dated snapshots
                if r.get("pos_abb") not in ("QB", "RB", "WR", "TE"):
                    continue
                self.by_player[r["gsis_id"]].append((r["dt"], int(num(r["pos_rank"], 9))))
            elif r.get("week"):                    # older: one chart a week
                if r.get("formation") != "Offense" or r.get("game_type") != "REG":
                    continue
                self.by_player[r["gsis_id"]].append((int(r["week"]), int(num(r["depth_team"], 9))))
        for v in self.by_player.values():
            v.sort(key=lambda x: str(x[0]).zfill(3) if isinstance(x[0], int) else x[0])

    def rank(self, gsis: str | None, week: int, kickoff: datetime) -> int | None:
        snaps = self.by_player.get(gsis or "")
        if not snaps:
            return None
        best = None
        cut = kickoff.strftime("%Y-%m-%dT%H:%M:%SZ")
        for when, rank in snaps:
            if isinstance(when, int) and when <= week or isinstance(when, str) and when < cut:
                best = rank
        return best


def reason_of(row: dict) -> str | None:
    """The reason behind an nflverse report line: the practice line's (practice_primary_injury),
    else the game-status line's (report_primary_injury); None when neither is given."""
    for k in ("practice_primary_injury", "report_primary_injury"):
        v = row.get(k)
        if v and isinstance(v, str) and v.strip() and v != "NA":
            return v
    return None


class PlayProbability:
    """Chance a player plays, by injury status, final practice and the line's reason, learned
    from 2020+ injury reports against who actually took snaps.

    The reason splits each status|practice cell in two (status.reason_class): not an injury (rest,
    personal: "ni") and injured ("inj"). A final-report no-status DNP plays about 90% of the time
    when resting or away, 29% when injured (pooled 70%; reports/research_noninjury_reasons.md). A
    reason cell is shrunk to its pooled cell with SHRINK pseudo-rows (raw counts), so a thin cell
    reads close to the pooled one; a line with no known reason reads the pooled cell.

    Served for the player's OWN chance only (7 Dec 2026, "Own chance only"): `p` with the line's
    reason is his p_play (value = chance x value if he plays, lineups, auto-subs, waivers, trades,
    league odds, the card). Every reader that turns a teammate's listing into "out for roles" (rule 3's
    out_now, own_model's availability-weighted shares and starter choice, the row's p_play_roles) reads
    `p_roles`, the pooled cell, so our model's inputs and points are exactly as before. The split fed
    to teammates' roles failed the sound path at RB and TE on 2026 (z -1.26 each); as the player's own
    chance it is better calibrated in all six seasons 2021-26 (Brier z 6.6).
    """

    SPLIT = True        # the reason split, own chance only (p; teammates read p_roles)
    SHRINK = 20.0       # pseudo-rows of the pooled cell in a reason cell

    def __init__(self, seasons: dict[int, tuple[list[dict], set]], current: int):
        from model import season_share
        self.split = self.SPLIT
        tally = defaultdict(lambda: [0.0, 0.0, 0])
        for season, (reports, played) in seasons.items():
            w = season_share(season, current)
            seen = set()
            for r in reports:
                key = (r["gsis_id"], r["week"])
                if key in seen or not r["report_status"] and not r["practice_status"]:
                    continue
                seen.add(key)
                y = 1.0 if (r["gsis_id"], int(r["week"])) in played else 0.0
                k = self.key(r["report_status"], r["practice_status"])
                keys = [k]
                rc = AV.reason_class(reason_of(r))
                if rc:
                    keys.append(f"{k}|{rc}")
                for kk in keys:
                    tally[kk][0] += w * y
                    tally[kk][1] += w
                    tally[kk][2] += 1
        pooled = {k: a / b for k, (a, b, _) in tally.items() if b and k.count("|") == 1}
        self.n = {k: n for k, (_, _, n) in tally.items()}
        self.table = {}
        for k, (a, b, n) in tally.items():
            if not b:
                continue
            if k.count("|") == 1:
                self.table[k] = round(a / b, 3)
            else:
                base = pooled[k.rsplit("|", 1)[0]]
                self.table[k] = round((n * a / b + self.SHRINK * base) / (n + self.SHRINK), 3)

    @staticmethod
    def key(status: str | None, practice: str | None, reason: str | None = None) -> str:
        """The pooled cell "status|practice"; with a known reason, its split cell "status|practice|ni"
        or "...|inj" (status.reason_class)."""
        k = f"{status or 'none'}|{AV.practice(practice)}"
        rc = AV.reason_class(reason)
        return f"{k}|{rc}" if rc else k

    def p(self, status: str | None, practice: str | None, reason: str | None = None) -> float:
        """Chance he plays. No listing is 1; a status that rules him out (status.py: Out, a reserve
        list, not with the team) is 0; the rest is the learned table, keyed on the raw status, the
        practice line and its reason (the reason's cell when fitted, else the pooled cell)."""
        if not status and not practice:
            return 1.0
        if AV.is_out_now(status):
            return 0.0
        pooled = self.key(status, practice)
        if self.split and reason:
            hit = self.table.get(self.key(status, practice, reason))
            if hit is not None:
                return hit
        return self.table.get(pooled, 0.95 if not status else 0.6)

    def p_roles(self, status: str | None, practice: str | None) -> float:
        """A listed player's chance as his TEAMMATES' roles read it (rule 3's out_now, own_model's
        shares through the row's p_play_roles): the pooled status|practice cell, never the reason's.
        His own chance (`p` with the reason) is the split one."""
        return self.p(status, practice)


def pfr_advanced(f: Fetcher, season: int, current: int, pfr_to_gsis: dict[str, str]) -> dict[str, dict]:
    """PFR weekly advanced stats per "gsis|week": yards after contact, broken
    tackles and drops (efficiency signals: the biggest source of error)."""
    out = defaultdict(dict)
    for kind, cols in (("rush", ("rushing_yards_after_contact", "carries", "rushing_broken_tackles")),
                       ("rec", ("receiving_broken_tackles", "receiving_drop", "receiving_drop_pct"))):
        try:
            rows = f._csv(None, f"{NFLVERSE}/pfr_advstats/advstats_week_{kind}_{season}.csv",
                          max_age=_age(season, current), keep=("week", "game_type", "pfr_player_id") + cols)
        except Exception:  # noqa: BLE001 - optional source
            continue
        for r in rows:
            g = pfr_to_gsis.get(r["pfr_player_id"])
            if not g or r["game_type"] != "REG":
                continue
            d = out[f"{g}|{r['week']}"]
            for c in cols:
                d[c] = num(r[c])
    return dict(out)


ECR_URL = "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_fpecr_latest.csv"


NEWS_POSITIONS = ("QB", "RB", "WR", "TE", "K")


def live_news(players: dict, fresh: dict | None = None) -> dict:
    """Sleeper's news state now, for the ledger (ledger.NEWS_FIELDS, recorded on change): every
    QB/RB/WR/TE/K on a team who is in this week's projection files (`fresh`, whose player objects are
    refetched each build and override the daily /players/nfl copy) or has a depth-chart slot or an
    injury status. {player id: [values in NEWS_FIELDS order]}. No history exists for these fields
    (research 1 Dec 2026), so they are recorded to become testable, never used as inputs yet."""
    from ledger import NEWS_FIELDS
    fresh = fresh or {}
    out = {}
    for pid in set(players) | set(fresh):
        p = dict(players.get(pid) or {})
        p.update({k: v for k, v in (fresh.get(pid) or {}).items() if k in NEWS_FIELDS})
        if p.get("position") not in NEWS_POSITIONS and not set(p.get("fantasy_positions") or ()) & set(NEWS_POSITIONS):
            continue
        if not p.get("team"):
            continue
        if pid not in fresh and p.get("depth_chart_order") is None and not p.get("injury_status"):
            continue
        out[pid] = [p.get(k) for k in NEWS_FIELDS]
    return out


def live_signals(f: Fetcher, players: dict | None = None, season: int | None = None,
                 week: int | None = None) -> dict:
    """Signals that only exist "right now", so they can't be validated on past
    weeks and get no weight in the matrix:
      - FantasyPros consensus ranks via DynastyProcess: recorded in the prediction ledger only
        (`ecr`: numeric weekly and ROS ranks, with the scrape date and fetch time). Never an input,
        a value or a page number (owner, 5 Dec 2026: expert rankings left the model; `experts`
        stays an empty dict for old readers).
      - Sleeper trending adds: how many Sleeper users added a player in the last 24 hours
        (display; recorded in the ledger with its fetch time, scripts/ledger.py update_signals).
    With `players` (Sleeper's /players/nfl), Sleeper's news state too (`news`, live_news).
    """
    out = {"experts": {}, "trending": {}, "experts_date": None, "ecr": {}, "experts_fetched_at": None,
           "trending_fetched_at": None}
    try:
        ids = f._csv(None, "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv",
                     max_age=24 * 3600, keep=("fantasypros_id", "sleeper_id"))
        fp_to_sleeper = {r["fantasypros_id"]: r["sleeper_id"] for r in ids
                         if r["fantasypros_id"] not in ("", "NA") and r["sleeper_id"] not in ("", "NA")}
        label = "FantasyPros consensus ranks (DynastyProcess)"
        rows = f._csv(label, ECR_URL, max_age=12 * 3600,
                      keep=("page_type", "id", "pos", "ecr", "scrape_date", "team"))
        out["experts_fetched_at"] = (f.refreshed.get(label) or {}).get("fetched_at")
        for r in rows:
            kind = r["page_type"].split("-")[0]
            if kind not in ("weekly", "redraft") or r["page_type"].endswith(("overall", "op", "idp")):
                continue
            # The numeric record (weekly and ROS, defenses by team) for the ledger.
            pid = (ecr_team(r.get("team")) if r["pos"] in ("DST", "DEF") else fp_to_sleeper.get(r["id"]))
            if pid and kind in ("weekly", "redraft") and num(r["ecr"], None) is not None:
                e = out["ecr"].setdefault(pid, {"pos": "DEF" if r["pos"] == "DST" else r["pos"]})
                e["wk" if kind == "weekly" else "ros"] = num(r["ecr"])
            if pid and kind in ("weekly", "redraft"):
                out["experts_date"] = r["scrape_date"]
    except Exception:  # noqa: BLE001
        pass
    try:
        for r in f.sleeper("/players/nfl/trending/add?lookback_hours=24&limit=300"):
            out["trending"][r["player_id"]] = r["count"]
        out["trending_fetched_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:  # noqa: BLE001
        pass
    if players:   # Sleeper's news state, recorded on change in the ledger (no history exists)
        try:
            fresh = {}
            if season and week:
                import actuals
                fresh = actuals.live_players(f, season, week)
            out["news"] = live_news(players, fresh)
            out["news_fetched_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:  # noqa: BLE001
            pass
        try:  # written news (scripts/news_text.py): dated signals for the ledger, no weight until tested
            import os
            import news_text
            out["news_text"] = news_text.live(out.get("news") or {}, players, os.environ.get("LEDGER_DIR"), season, week)
        except Exception:  # noqa: BLE001
            pass
    return out


# FantasyPros team codes -> Sleeper's defense ids
_FP_TEAM = {"JAC": "JAX", "LA": "LAR", "WSH": "WAS", "OAK": "LV", "LVR": "LV"}


def ecr_team(t: str | None) -> str | None:
    t = (t or "").upper()
    return _FP_TEAM.get(t, t) or None


def rest_days(game: dict, home: bool) -> float | None:
    return num(game.get("home_rest" if home else "away_rest"), None)


def coach_lean(f_pbp: dict[int, dict], schedule: list[dict], season: int, week: int, current: int) -> dict[str, float]:
    """Head coach's pass rate over expected (neutral situations), from every
    earlier game he coached since 2020, current season weighted most. Keyed
    by the team he coaches in (season, week)."""
    from model import season_share
    coach_of = {}
    for g in schedule:
        s, w = int(g["season"]), int(g["week"])
        coach_of[(s, g["home_team"], w)] = g.get("home_coach")
        coach_of[(s, g["away_team"], w)] = g.get("away_coach")
    acc = defaultdict(lambda: [0.0, 0.0])
    for s, agg in f_pbp.items():
        if s > season:
            continue
        for key, (tot, n) in agg["proe"].items():
            team, wk = key.split("|")
            wk = int(wk)
            if s == season and wk >= week:
                continue
            c = coach_of.get((s, team, wk))
            if c and n:
                wt = season_share(s, current) * n
                acc[c][0] += wt * tot / n
                acc[c][1] += wt
    lean = {c: a / (b + 1e-9) for c, (a, b) in acc.items() if b}
    out = {}
    for (s, team, w), c in coach_of.items():
        if s == season and w == week:
            out[team] = lean.get(c, 0.0)
    return out


# Stadium coordinates for weather (outdoor and open-roof venues; domes skip weather): scripts/game_wx.py.
from game_wx import STADIUMS  # noqa: E402


_FORECASTS: dict = {}


def forecast_weather(stadium_id: str, kickoff: datetime) -> dict | None:
    """Open-Meteo forecast at kickoff (live boards only; free, no key). One request per game a
    run: every player row of the game (and a second pass over games under way) reuses it."""
    key = (stadium_id, kickoff)
    if key not in _FORECASTS:
        _FORECASTS[key] = _forecast(stadium_id, kickoff)
    return _FORECASTS[key]


def _forecast(stadium_id: str, kickoff: datetime) -> dict | None:
    if stadium_id not in STADIUMS:
        return None
    lat, lon = STADIUMS[stadium_id]
    day = kickoff.strftime("%Y-%m-%d")
    try:
        body, _ = _get(forecast_url(lat, lon, day), tries=2)
    except Exception:  # noqa: BLE001
        return None
    return parse_forecast(body, kickoff)


def forecast_url(lat, lon, day: str) -> str:
    """Open-Meteo's hourly forecast for one day: wind speed (mph) and the direction it blows from
    (degrees, 0 = north), rain and temperature."""
    return (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=wind_speed_10m,"
            f"wind_direction_10m,precipitation,temperature_2m&wind_speed_unit=mph&timezone=UTC"
            f"&start_date={day}&end_date={day}")


def parse_forecast(body, kickoff: datetime) -> dict:
    """The kickoff hour of an Open-Meteo response. wind_dir_deg: where the wind comes from (the
    meteorological convention), None when the response has no direction; display only, never an input."""
    h = json.loads(body)["hourly"]
    i = min(kickoff.hour, len(h["time"]) - 1)
    dirs = h.get("wind_direction_10m") or []
    deg = num(dirs[i], None) if i < len(dirs) else None
    return {"wind": h["wind_speed_10m"][i], "rain_mm": h["precipitation"][i],
            "temp_f": h["temperature_2m"][i] * 9 / 5 + 32,
            "wind_dir_deg": None if deg is None else round(deg) % 360}


def rain_row(game: dict, wx: dict, live: bool, on=None) -> dict:
    """{"rain_mm": ...} for a row while a rain switch is on (blend_model.RAIN_X_POS or RAIN_LAYER_POS; `on`
    overrides), else {} so every row is today's, key for key. History: the archive's as-played value
    (game_wx.rain_at; None where unread). Live: the forecast's kickoff hour (game_weather's rain_mm), None when
    the weather is the flagged default (no forecast)."""
    if on is None:
        import blend_model as BM
        on = bool(BM.RAIN_X_POS or BM.RAIN_LAYER_POS)
    if not on:
        return {}
    if not live:
        import game_wx as WX
        return {"rain_mm": WX.rain_at(game)}
    return {"rain_mm": None if wx.get("wind_missing") else num(wx.get("rain_mm"), None)}


def game_weather(game: dict, live: bool, now: datetime | None = None) -> dict:
    """Wind (mph) and temperature for outdoor games (scripts/game_wx.py has the order and why).
    History: the schedule's as-played values, else the Open-Meteo archive fill (observed, rescaled to the
    schedule). Live: the schedule's, else the forecast; a game already kicked off reads the forecast logged
    before its kickoff. With none of these the old default (8.0 mph, 55F) comes back flagged
    `wind_missing: True` and source "default", so it is never taken for a measured value."""
    import game_wx as WX
    if game.get("roof") in ("dome", "closed"):
        return {"wind": 0.0, "temp_f": 70.0, "rain_mm": 0.0, "source": "dome", "wind_missing": False}
    wind, temp = num(game.get("wind"), None), num(game.get("temp"), None)
    if wind is not None:
        return {"wind": wind, "temp_f": temp if temp is not None else 55.0, "rain_mm": 0.0, "source": "schedule",
                "wind_missing": False}
    if not live:
        obs = WX.observed(game)
        if obs:
            return {**obs, "temp_f": obs["temp_f"] if obs["temp_f"] is not None else 55.0, "wind_missing": False}
    else:
        now = now or datetime.now(timezone.utc)
        try:
            ko = kickoff_utc(game)
        except (KeyError, ValueError):
            ko = None
        if ko is not None and now >= ko:
            pre = WX.pregame_forecast(game)
            if pre:
                return {**pre, "temp_f": pre["temp_f"] if pre.get("temp_f") is not None else 55.0,
                        "rain_mm": pre.get("rain_mm") or 0.0, "source": "Open-Meteo forecast (before kickoff)",
                        "wind_missing": False}
        if ko is not None:
            fc = forecast_weather(WX.venue(game), ko)
            if fc:
                WX.record_forecast(game, fc, now)     # logged only when fetched before kickoff
                # No pre-kickoff log for a game under way (the old behaviour): served, but labelled as fetched late.
                src = "Open-Meteo forecast (after kickoff)" if now >= ko else "Open-Meteo forecast"
                return {**fc, "source": src, "wind_missing": False}
    return {**WX.DEFAULT, "source": "default", "wind_missing": True}


def sleeper_week_proj(f: Fetcher, season: int, week: int, live: bool = False) -> dict[str, dict]:
    from actuals import week_projections
    try:
        return week_projections(f, season, week, live=live)
    except Exception:  # noqa: BLE001
        return {}

