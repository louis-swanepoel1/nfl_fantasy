"""Game weather the schedule leaves blank: an observed fill for played outdoor games, and the
pre-kickoff forecast log for live builds (reports/wind_fill.md).

    python scripts/game_wx.py fill [--seasons 2020-2026] [--max-requests N]   # Open-Meteo archive -> data/weather
    python scripts/game_wx.py status                                           # coverage by season
    python scripts/game_wx.py check [--n 5]                                    # spot-check filled games

Why: nflverse's games.csv (temp and wind as played, from PFR) stopped filling after 2026 Week 4, and has holes
before (2022: 91 of 187 outdoor games). Rows without a value took 8.0 mph and 55F as if real.

Where each game's weather comes from (features.game_weather, in order):
 1. dome or closed roof: no weather (wind 0, 70F), as before;
 2. the schedule's as-played values, as before;
 3. history (live=False): this fill, Open-Meteo's archive (ERA5 reanalysis) at the kickoff hour, put on the
    schedule's scale by a linear fit on games that have both (`calibration`). Observed weather, like 2: the
    2020-25 rows the inputs were fitted on are as-played, so a 2026 row is filled the same way;
 4. live (the coming week): Open-Meteo's forecast. A forecast fetched before kickoff is logged
    (`.cache/wx_forecasts.json`); a game already under way reads its logged pre-kickoff forecast, never one
    fetched after kickoff (point-in-time, as `matrix.live_pregame` wants);
 5. otherwise the old default (8.0 mph, 55F) with source "default" and `wind_missing: True`, so a default is
    never taken for a value (matrix rows carry `wind_src`).

Not filled: a retractable roof left open (`open`; PFR never records them and the archive's 10 m wind is not the
bowl's), an unknown roof, a game in the last ARCHIVE_DELAY days (the archive is about 5 days behind) and a venue
without coordinates. They stay missing. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import CACHE, ROOT, kickoff_utc, num  # noqa: E402

FILL_PATH = ROOT / "data" / "weather" / "game_wx.json"    # committed: the backfill and its calibration
CACHE_FILL = CACHE / "game_wx.json"                        # later games filled by builds (same format)
FORECAST_LOG = CACHE / "wx_forecasts.json"                 # forecasts fetched before kickoff
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
ARCHIVE_DELAY = timedelta(days=6)
MIN_CAL = 60                    # games with both values needed before the archive is rescaled
DEFAULT = {"wind": 8.0, "temp_f": 55.0, "rain_mm": 0.0}
FILLABLE_ROOFS = ("outdoors",)
NO_WEATHER_ROOFS = ("dome", "closed")
SOURCE = "Open-Meteo archive"
RAIN_HIST = ROOT / "data" / "training" / "rain_hist.json.gz"   # reports/research_rain_blend.md (scripts/dev/rainx/hist.py)
_RAIN = {}


def rain_hist(path=None) -> dict:
    """The committed rain history: {"games": {game_id: [kickoff-hour mm, game's three-hour mm, snowfall cm, temp C]},
    "indoor": [...], "open": [...], "missing": [...]}; {} when the file is absent or unreadable. Read once."""
    p = Path(path or RAIN_HIST)
    if p not in _RAIN:
        import gzip
        try:
            _RAIN[p] = json.loads(gzip.decompress(p.read_bytes()))
        except (OSError, ValueError):
            _RAIN[p] = {}
    return _RAIN[p]


def rain_at(game: dict, path=None):
    """A played game's as-played rain (mm in the hour ending at the kickoff hour, the label the live forecast
    reads): 0.0 under a dome or closed roof, the archive's value outdoors, None where it was not read (an open
    retractable roof, a game the archive did not hold yet)."""
    if game.get("roof") in NO_WEATHER_ROOFS:
        return 0.0
    rec = (rain_hist(path).get("games") or {}).get(game.get("game_id") or "")
    if rec is not None:
        return float(rec[0])
    if path is None and game.get("roof") in FILLABLE_ROOFS:
        # A game played after the committed history was built: the archive fill builds and the training job's
        # refresh keep (the same archive, the same kickoff-hour label; `at_kickoff`).
        raw = (store().get("games") or {}).get(game.get("game_id") or "")
        if raw and raw.get("wind_raw") is not None:
            return float(raw.get("rain_mm") or 0.0)
    return None

# Venues: outdoor and open-roof stadiums (domes skip weather), by nflverse stadium_id.
STADIUMS = {
    "BUF00": (42.774, -78.787), "MIA00": (25.958, -80.239), "NWE00": (42.091, -71.264), "NYC01": (40.813, -74.074),
    "BAL00": (39.278, -76.623), "CIN00": (39.095, -84.516), "CLE00": (41.506, -81.700), "PIT00": (40.447, -80.016),
    "DEN00": (39.744, -105.020), "KAN00": (39.049, -94.484), "JAX00": (30.324, -81.637), "TEN00": (36.166, -86.771),
    "CHI98": (41.862, -87.617), "GNB00": (44.501, -88.062), "PHI00": (39.901, -75.168), "WAS00": (38.908, -76.864),
    "CAR00": (35.226, -80.853), "TAM00": (27.976, -82.503), "SFO01": (37.403, -121.970), "SEA00": (47.595, -122.332),
    "LAX01": (33.953, -118.339),
    # nflverse's ids for New England and Tennessee (the two above are older spellings), and outdoor venues abroad
    "BOS00": (42.091, -71.264), "NAS00": (36.166, -86.771), "LON00": (51.556, -0.280), "LON02": (51.604, -0.066),
    "GER00": (48.219, 11.625), "FRA00": (50.069, 8.645), "MEX00": (19.303, -99.150), "SAO00": (-23.545, -46.474),
    "LAX97": (33.864, -118.261),
}
# A "home" game played abroad keeps the home team's stadium_id (JAX00 at Tottenham): the stadium name wins.
NAMED_VENUES = (("tottenham", "LON02"), ("wembley", "LON00"), ("allianz", "GER00"), ("deutsche bank park", "FRA00"),
                ("azteca", "MEX00"), ("banorte", "MEX00"), ("corinthians", "SAO00"))


def venue(game: dict) -> str:
    """The venue id whose coordinates hold this game's weather."""
    name = (game.get("stadium") or "").lower()
    for key, vid in NAMED_VENUES:
        if key in name:
            return vid
    return game.get("stadium_id") or ""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# The archive
# ---------------------------------------------------------------------------
def archive_url(lat: float, lon: float, start: str, end: str) -> str:
    """Hourly wind (mph), temperature and rain from Open-Meteo's archive, in UTC, for start..end (YYYY-MM-DD)."""
    return (f"{ARCHIVE}?latitude={lat}&longitude={lon}&hourly=wind_speed_10m,temperature_2m,precipitation"
            f"&wind_speed_unit=mph&timezone=UTC&start_date={start}&end_date={end}")


def hour_key(kickoff: datetime) -> str:
    """Open-Meteo's time label for the hour the game kicks off in (UTC)."""
    return kickoff.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:00")


def at_kickoff(hourly: dict, kickoff: datetime) -> dict | None:
    """The kickoff hour of an archive response (`hourly` block), raw; None when the hour is absent or blank."""
    times = hourly.get("time") or []
    key = hour_key(kickoff)
    if key not in times:
        return None
    i = times.index(key)

    def val(name):
        xs = hourly.get(name) or []
        return num(xs[i], None) if i < len(xs) else None
    wind, temp = val("wind_speed_10m"), val("temperature_2m")
    if wind is None:
        return None
    return {"wind_raw": round(wind, 2), "temp_f_raw": None if temp is None else round(temp * 9 / 5 + 32, 1),
            "rain_mm": val("precipitation") or 0.0, "hour": key}


def needs_fill(g: dict, now: datetime, have: dict) -> bool:
    """A played outdoor game whose schedule has no wind, old enough for the archive, not yet filled."""
    if g.get("roof") not in FILLABLE_ROOFS or num(g.get("wind"), None) is not None:
        return False
    return wants_archive(g, now) and g.get("game_id") not in have


def wants_archive(g: dict, now: datetime) -> bool:
    if g.get("roof") not in FILLABLE_ROOFS or g.get("home_score") in (None, "", "NA"):
        return False
    if venue(g) not in STADIUMS:
        return False
    try:
        return kickoff_utc(g) + ARCHIVE_DELAY <= now
    except (KeyError, ValueError):
        return False


def plan(games: list[dict], now: datetime, have: dict, calib_sample: bool = True) -> list[dict]:
    """One archive request per venue and season, spanning the games to fill there. With calib_sample, games
    that have the schedule's wind ride along (the calibration's sample) at no extra request."""
    groups: dict = {}
    for g in games:
        if not wants_archive(g, now) or g.get("game_id") in have:
            continue
        missing = num(g.get("wind"), None) is None
        if not missing and not calib_sample:
            continue
        groups.setdefault((venue(g), str(g.get("season"))), []).append(g)
    out = []
    for (vid, season), gs in sorted(groups.items()):
        if not any(num(g.get("wind"), None) is None for g in gs) and not calib_sample:
            continue
        days = sorted(kickoff_utc(g).strftime("%Y-%m-%d") for g in gs)
        lat, lon = STADIUMS[vid]
        out.append({"venue": vid, "season": season, "url": archive_url(lat, lon, days[0], days[-1]), "games": gs})
    return out


def fill(games: list[dict], fetch, store: dict, now: datetime | None = None, max_requests: int | None = None,
         calib_sample: bool = True, on_progress=None) -> dict:
    """Fetch the planned requests (fetch(url) -> bytes) into store["games"]: {game_id: raw kickoff hour}.
    Stops at the first failed request (e.g. Open-Meteo's daily limit), keeping what was filled, and says so
    in the result. Returns {"requests" (answered), "filled", "error"}."""
    now = now or utc_now()
    have = store.setdefault("games", {})
    done, filled, error = 0, 0, None
    for req in plan(games, now, have, calib_sample):
        if max_requests is not None and done >= max_requests:
            break
        try:
            body = json.loads(fetch(req["url"]))
        except Exception as e:  # noqa: BLE001
            error = f"{type(e).__name__}: {e}"
            break
        if body.get("error"):
            error = str(body.get("reason") or "error")
            break
        done += 1
        hourly = body.get("hourly") or {}
        for g in req["games"]:
            raw = at_kickoff(hourly, kickoff_utc(g))
            if raw is not None:
                have[g["game_id"]] = {**raw, "venue": req["venue"]}
                filled += 1
        if on_progress:
            on_progress(req, store)
    store["fetched"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"requests": done, "filled": filled, "error": error}


def calibrate(store: dict, games: list[dict]) -> dict:
    """Least squares of the schedule's wind (and temperature) on the archive's, over games with both. Fewer than
    MIN_CAL pairs: identity. Returns {"wind": {a, b, n, mae_raw, mae_cal}, "temp": {...}}."""
    by_id = {g.get("game_id"): g for g in games}
    out = {}
    for name, sched_key, raw_key in (("wind", "wind", "wind_raw"), ("temp", "temp", "temp_f_raw")):
        pairs = []
        for gid, raw in (store.get("games") or {}).items():
            g = by_id.get(gid)
            y = num((g or {}).get(sched_key), None)
            x = raw.get(raw_key)
            if y is not None and x is not None:
                pairs.append((x, y))
        n = len(pairs)
        a, b = 0.0, 1.0
        if n >= MIN_CAL:
            mx = sum(x for x, _ in pairs) / n
            my = sum(y for _, y in pairs) / n
            sxx = sum((x - mx) ** 2 for x, _ in pairs)
            if sxx > 0:
                b = sum((x - mx) * (y - my) for x, y in pairs) / sxx
                a = my - b * mx
        mae_raw = sum(abs(y - x) for x, y in pairs) / n if n else None
        mae_cal = sum(abs(y - (a + b * x)) for x, y in pairs) / n if n else None
        out[name] = {"a": round(a, 4), "b": round(b, 4), "n": n,
                     "mae_raw": None if mae_raw is None else round(mae_raw, 3),
                     "mae_cal": None if mae_cal is None else round(mae_cal, 3)}
    return out


def scaled(raw: dict, cal: dict | None) -> dict:
    """An archive record on the schedule's scale: wind (mph, never below 0) and temperature (F)."""
    cw = (cal or {}).get("wind") or {"a": 0.0, "b": 1.0}
    ct = (cal or {}).get("temp") or {"a": 0.0, "b": 1.0}
    wind = max(0.0, cw["a"] + cw["b"] * raw["wind_raw"])
    t = raw.get("temp_f_raw")
    return {"wind": round(wind, 1), "temp_f": None if t is None else round(ct["a"] + ct["b"] * t, 1),
            "rain_mm": raw.get("rain_mm") or 0.0}


# ---------------------------------------------------------------------------
# Reading the fill (features.game_weather)
# ---------------------------------------------------------------------------
_STORE: dict | None = None


def load(paths: tuple[Path, ...] | None = None) -> dict:
    """The committed fill and the builds' later fills, merged (the committed calibration)."""
    merged = {"games": {}, "calibration": None}
    for p in paths or (FILL_PATH, CACHE_FILL):
        try:
            d = json.loads(Path(p).read_text())
        except (OSError, ValueError):
            continue
        merged["games"].update(d.get("games") or {})
        if d.get("calibration") and merged["calibration"] is None:
            merged["calibration"] = d["calibration"]
    return merged


def store() -> dict:
    global _STORE
    if _STORE is None:
        _STORE = load()
    return _STORE


def calibrated(data: dict) -> bool:
    """True once the wind calibration rests on MIN_CAL+ pairs: only then is the archive on the schedule's scale."""
    return ((data.get("calibration") or {}).get("wind") or {}).get("n", 0) >= MIN_CAL


def observed(game: dict, data: dict | None = None, require_cal: bool = True) -> dict | None:
    """The archive's weather for a played game, on the schedule's scale; None when not filled. Never a default.
    Served (require_cal) only once the calibration has MIN_CAL+ pairs: raw ERA5 10 m wind is not PFR's scale
    (Baltimore, 23 pairs: +2.1 mph on average), so an identity-scaled fill stays out of the rows until the
    backfill is committed (that commit is the adoption step: refit and full check, reports/wind_fill.md)."""
    data = data if data is not None else store()
    if require_cal and not calibrated(data):
        return None
    raw = (data.get("games") or {}).get(game.get("game_id") or "")
    if not raw or raw.get("wind_raw") is None:
        return None
    return {**scaled(raw, data.get("calibration")), "source": SOURCE}


# ---------------------------------------------------------------------------
# Pre-kickoff forecasts (live builds)
# ---------------------------------------------------------------------------
_LOG: dict | None = None


def forecast_key(game: dict) -> str:
    return game.get("game_id") or f"{venue(game)}|{game.get('gameday')}|{game.get('gametime')}"


def _log(path: Path | None = None) -> dict:
    global _LOG
    if path is not None:
        try:
            return json.loads(Path(path).read_text())
        except (OSError, ValueError):
            return {}
    if _LOG is None:
        try:
            _LOG = json.loads(FORECAST_LOG.read_text())
        except (OSError, ValueError):
            _LOG = {}
    return _LOG


def record_forecast(game: dict, fc: dict, now: datetime | None = None, path: Path | None = None) -> bool:
    """Log a forecast fetched before kickoff (the latest wins). One fetched at or after kickoff is not logged."""
    now = now or utc_now()
    ko = kickoff_utc(game)
    if now >= ko or not fc or fc.get("wind") is None:
        return False
    log = _log(path)
    vals = {k: fc.get(k) for k in ("wind", "temp_f", "rain_mm", "wind_dir_deg")}
    prev = log.get(forecast_key(game)) or {}
    if prev.get("kickoff") == ko.strftime("%Y-%m-%dT%H:%M:%SZ") and all(prev.get(k) == v for k, v in vals.items()):
        return True     # the same forecast (game_weather runs once per player row): already logged before kickoff
    log[forecast_key(game)] = {**vals, "fetched": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "kickoff": ko.strftime("%Y-%m-%dT%H:%M:%SZ")}
    target = Path(path) if path is not None else FORECAST_LOG
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(log, sort_keys=True))
    except OSError:
        return False
    return True


def pregame_forecast(game: dict, path: Path | None = None) -> dict | None:
    """The last forecast logged before this game's kickoff; None when there is none (a record dated at or
    after kickoff is never served)."""
    rec = _log(path).get(forecast_key(game))
    if not rec:
        return None
    try:
        fetched = datetime.strptime(rec["fetched"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (KeyError, ValueError):
        return None
    if fetched >= kickoff_utc(game) or rec.get("wind") is None:
        return None
    return {k: rec.get(k) for k in ("wind", "temp_f", "rain_mm", "wind_dir_deg")}


def served_forecasts(games: list[dict], now: datetime | None = None, path: Path | None = None) -> dict:
    """This build's record of the forecasts it serves for `games` (a week's schedule rows), for the ledger's signals
    (ledger.update_signals "wx"; reports/rain_switch_build.md): {"at", "games": {game_id: {rain_mm, wind, temp_f,
    fetched, kickoff}}, "missing": [game_id]}. A game under a dome or closed roof has no weather and is left out;
    `games` holds the latest forecast logged before kickoff; `missing` names the outdoor or open-roof games still
    to kick off with no logged forecast (the rain input reads no rain there)."""
    now = now or utc_now()
    log = _log(path)
    out = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "games": {}, "missing": []}
    for g in sorted(games, key=lambda g: str(g.get("game_id") or "")):
        if g.get("roof") in NO_WEATHER_ROOFS or not g.get("game_id"):
            continue
        try:
            ko = kickoff_utc(g)
        except (KeyError, ValueError):
            continue
        rec = log.get(forecast_key(g)) or {}
        kick = ko.strftime("%Y-%m-%dT%H:%M:%SZ")
        if rec.get("kickoff") == kick and rec.get("wind") is not None and str(rec.get("fetched") or "") < kick:
            out["games"][g["game_id"]] = {"rain_mm": rec.get("rain_mm"), "wind": rec.get("wind"),
                                          "temp_f": rec.get("temp_f"), "fetched": rec["fetched"], "kickoff": kick}
        elif now < ko:
            out["missing"].append(g["game_id"])
    return out


# ---------------------------------------------------------------------------
# Builds: fill the season's newly archived games into the cache
# ---------------------------------------------------------------------------
def refresh(schedule: list[dict], season: int, fetch=None, max_requests: int = 6,
            path: Path | None = None, now: datetime | None = None) -> dict:
    """Fill this season's played outdoor games the schedule and the fill both lack (at most max_requests
    archive calls, no calibration sample) into the cache file; the merged store is reloaded."""
    global _STORE
    path = Path(path) if path is not None else CACHE_FILL
    known = store()["games"]
    games = [g for g in schedule if str(g.get("season")) == str(season)]
    try:
        cache = json.loads(path.read_text())
    except (OSError, ValueError):
        cache = {"games": {}}
    have = {**known, **cache.get("games", {})}
    todo = [g for g in games if needs_fill(g, now or utc_now(), have)]
    if not todo:
        return {"requests": 0, "filled": 0, "error": None}
    fetch = fetch or _build_fetch
    tmp = {"games": dict(cache.get("games", {}))}
    res = fill(todo, fetch, tmp, now=now, max_requests=max_requests, calib_sample=False)
    if res["filled"]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(tmp, sort_keys=True))
        _STORE = None
    return res


def _fetch(url: str) -> bytes:
    from sources import _get
    body, _ = _get(url, tries=2)
    return body


def _build_fetch(url: str, timeout: float = 20.0) -> bytes:
    """A build's archive call: one try and a short timeout (a 429 or a slow host stops the fill at once;
    the next build tries again), so the fill never holds a build up by more than a few seconds a call."""
    import urllib.request
    from sources import UA
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as resp:
        return resp.read()


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------
def read_games(path: Path = CACHE / "games.csv") -> list[dict]:
    with Path(path).open(newline="") as fh:
        return [r for r in csv.DictReader(fh) if r.get("game_type") == "REG"]


def coverage(games: list[dict], data: dict, seasons) -> dict:
    """{season: {outdoor, schedule, archive, missing, open, ...}} for played REG games."""
    out = {}
    for s in seasons:
        c = {"played": 0, "outdoor": 0, "schedule": 0, "archive": 0, "missing": 0, "open_or_unknown": 0}
        for g in games:
            if str(g.get("season")) != str(s) or g.get("home_score") in ("", None, "NA"):
                continue
            c["played"] += 1
            roof = g.get("roof")
            if roof in NO_WEATHER_ROOFS:
                continue
            if roof not in FILLABLE_ROOFS:
                c["open_or_unknown"] += 1
                continue
            c["outdoor"] += 1
            if num(g.get("wind"), None) is not None:
                c["schedule"] += 1
            elif observed(g, data, require_cal=False):
                c["archive"] += 1
            else:
                c["missing"] += 1
        out[s] = c
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("fill", "status", "check"))
    ap.add_argument("--seasons", default="2020-2026")
    ap.add_argument("--max-requests", type=int)
    ap.add_argument("--n", type=int, default=5)
    a = ap.parse_args(argv)
    lo, _, hi = a.seasons.partition("-")
    seasons = list(range(int(lo), int(hi or lo) + 1))
    games = [g for g in read_games() if int(g["season"]) in seasons]
    if a.cmd == "fill":
        try:
            data = json.loads(FILL_PATH.read_text())
        except (OSError, ValueError):
            data = {"games": {}}

        def save(_req=None, d=data):
            FILL_PATH.parent.mkdir(parents=True, exist_ok=True)
            d["calibration"] = calibrate(d, games)
            FILL_PATH.write_text(json.dumps(d, sort_keys=True, indent=0))
        def polite(url):   # one call a second: Open-Meteo's free tier counts per minute, hour and day
            time.sleep(1.0)
            return _fetch(url)
        res = fill(games, polite, data, max_requests=a.max_requests, on_progress=save)
        save()
        print(json.dumps({**res, "calibration": data["calibration"]}, indent=1))
        if res["error"]:
            print(f"stopped early: {res['error']} (run again to continue; filled games are kept)")
        return
    data = load()
    if a.cmd == "status":
        for s, c in coverage(games, data, seasons).items():
            print(s, c)
        print("calibration", data.get("calibration"))
        return
    by_id = {g["game_id"]: g for g in games}
    shown = 0
    for gid, raw in sorted(data["games"].items()):
        g = by_id.get(gid)
        if not g or num(g.get("wind"), None) is not None:
            continue
        print(gid, g.get("stadium"), raw["hour"], "archive raw", raw["wind_raw"], "->", observed(g, data, require_cal=False))
        shown += 1
        if shown >= a.n:
            break


if __name__ == "__main__":
    main()
