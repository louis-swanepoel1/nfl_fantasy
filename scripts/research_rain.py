"""Rain research (offline; numpy). reports/research_rain.md. Owner, 16 Dec 2026: "rain is much more relevant. It
makes it much harder to catch the ball."

    PY scripts/research_rain.py fill        # Open-Meteo archive: hourly precipitation for outdoor games -> .cache
    PY scripts/research_rain.py coverage    # games read, by season; the play-by-play weather text as a check
    PY scripts/research_rain.py measure     # served numbers (research_strong_wind.measure) + rain, catches
    PY scripts/research_rain.py bands       # residual by rain band, each position and its lead group
    PY scripts/research_rain.py catch       # catch rate by rain band, WR / TE / RB
    PY scripts/research_rain.py register    # the ideas and their one primary each, before scoring
    PY scripts/research_rain.py score       # the registered primaries (protocol.Registry, protocol.verdict)
    PY scripts/research_rain.py forecast    # logged pre-kickoff forecasts against the archive

The fill follows scripts/game_wx.py (one request per venue and season, the kickoff hour in UTC), kept in
.cache/rain_wx.json (git-ignored): the kickoff-hour label and the three after it (the game's three hours; Open-Meteo
labels an hour's precipitation by the hour it ends). Open-Meteo's daily limit for this network stopped that fill at
101 games (16 Dec 2026; `fill` resumes, and stops at the first refused call), so the bands read the one value every
outdoor game has: precipitation in the hour ending at the kickoff hour, which the wind fill already stored
(data/weather/game_wx.json `rain_mm`). A dome or closed roof is 0; an open retractable roof is left out.
Bands (mm in that hour): none (< 0.1), light (< 1), moderate (1 to 2.5), heavy (2.5+); snow (0.1+ at 0 C or
colder) apart.
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import pickle
import sys
import time
from datetime import timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import game_wx as GW  # noqa: E402
from sources import CACHE, ROOT, kickoff_utc, num  # noqa: E402

FILL = CACHE / "rain_wx.json"
OUT = Path(os.environ.get("RAIN_OUT") or CACHE / "rainwork")
REG = ROOT / "reports" / "registry" / "research_rain.jsonl"
SEASONS = list(range(2020, 2027))
T = list(range(2021, 2027))
TRACE, LIGHT, MOD = 0.1, 1.0, 2.5
BANDS = ("indoor", "none", "light", "moderate", "heavy", "snow")
HOURLY = "precipitation,rain,snowfall,temperature_2m,weather_code"


def archive_url(lat, lon, start, end) -> str:
    return (f"{GW.ARCHIVE}?latitude={lat}&longitude={lon}&hourly={HOURLY}&timezone=UTC"
            f"&start_date={start}&end_date={end}")


def game_hours(hourly: dict, kickoff) -> dict | None:
    """The kickoff-hour label and the three after it (the game's three hours); None when the hours are absent."""
    times = hourly.get("time") or []
    k0 = kickoff.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    keys = [(k0 + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(4)]
    idx = {t: i for i, t in enumerate(times)}
    if any(k not in idx for k in keys):
        return None

    def vals(name):
        xs = hourly.get(name) or []
        return [num(xs[idx[k]], None) if idx[k] < len(xs) else None for k in keys]
    p = vals("precipitation")
    if any(v is None for v in p):
        return None
    return {"hour": keys[0], "precip": p, "rain": vals("rain"), "snow_cm": vals("snowfall"),
            "temp_c": vals("temperature_2m"), "code": vals("weather_code")}


def _fetch(url: str) -> bytes:
    """One archive call. curl first (the archive resets urllib's connections often from this network), else
    sources._get as scripts/game_wx.py."""
    import shutil
    import subprocess
    if shutil.which("curl"):
        r = subprocess.run(["curl", "-sS", "--fail", "--max-time", "40", "--retry", "2", url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout
        raise OSError(f"curl {r.returncode}: {r.stderr.decode(errors='replace')[:120]}")
    return GW._fetch(url)


def read_games() -> list[dict]:
    return [g for g in GW.read_games() if int(g["season"]) in SEASONS]


def fill(log=print, max_requests=None) -> dict:
    games = read_games()
    try:
        data = json.loads(FILL.read_text())
    except (OSError, ValueError):
        data = {"games": {}}
    have = data["games"]
    done = filled = 0
    error = None
    for req in GW.plan(games, GW.utc_now(), have, calib_sample=True):
        if max_requests is not None and done >= max_requests:
            break
        days = sorted(kickoff_utc(g).strftime("%Y-%m-%d") for g in req["games"])
        end = (kickoff_utc(max(req["games"], key=kickoff_utc)) + timedelta(days=1)).strftime("%Y-%m-%d")
        lat, lon = GW.STADIUMS[req["venue"]]
        time.sleep(1.0)
        try:
            body = json.loads(_fetch(archive_url(lat, lon, days[0], end)))
        except Exception as e:  # noqa: BLE001
            error = f"{type(e).__name__}: {e}"      # refused or dropped: stop, the next run picks it up
            break
        if body.get("error"):
            error = str(body.get("reason"))
            break
        done += 1
        for g in req["games"]:
            raw = game_hours(body.get("hourly") or {}, kickoff_utc(g))
            if raw is not None:
                have[g["game_id"]] = {**raw, "venue": req["venue"]}
                filled += 1
        data["fetched"] = GW.utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")
        FILL.write_text(json.dumps(data, sort_keys=True))
    log(json.dumps({"requests": done, "filled": filled, "error": error, "games": len(have)}))
    return data


def store() -> dict:
    """{game_id: hours}: the wind fill's kickoff-hour record (data/weather/game_wx.json and the builds' cache: every
    outdoor game, `rain_mm` and the raw temperature at the kickoff-hour label), overlaid by this fill's four hours
    where the archive has answered (.cache/rain_wx.json)."""
    out = {}
    for gid, raw in (GW.load().get("games") or {}).items():
        if raw.get("rain_mm") is None:
            continue
        t = raw.get("temp_f_raw")
        out[gid] = {"precip": [float(raw["rain_mm"]), None, None, None], "snow_cm": [None] * 4,
                    "temp_c": [None if t is None else (t - 32.0) / 1.8, None, None, None], "src": "wind fill"}
    try:
        for gid, raw in json.loads(FILL.read_text())["games"].items():
            out[gid] = {**raw, "src": "rain fill"}
    except (OSError, ValueError):
        pass
    return out


def rate(raw: dict) -> float:
    """The band's measure, the same for every game: precipitation in the hour ending at the kickoff hour (mm)."""
    return float(raw["precip"][0])


def game_rate(raw: dict) -> float | None:
    """Mean precipitation over the game's three hours (the three labels after the kickoff hour); None if unread."""
    p = raw["precip"][1:4]
    return None if any(v is None for v in p) else sum(p) / 3.0


def is_snow(raw: dict) -> bool:
    t = raw["temp_c"][0]
    return rate(raw) >= TRACE and t is not None and t <= 0.0


def band_of_game(g: dict, st: dict) -> str:
    roof = g.get("roof")
    if roof in GW.NO_WEATHER_ROOFS:
        return "indoor"
    raw = st.get(g.get("game_id") or "")
    if roof not in GW.FILLABLE_ROOFS or raw is None:
        return "unread"
    if is_snow(raw):
        return "snow"
    r = rate(raw)
    return "none" if r < TRACE else "light" if r < LIGHT else "moderate" if r < MOD else "heavy"


WET_WORDS = ("rain", "shower", "drizzle", "snow", "sleet", "thunder", "storm", "flurr", "wintry")


def text_wet(text: str) -> bool | None:
    """What the play-by-play's weather text says: True wet, False dry, None when it has no description."""
    t = (text or "").lower().split("temp:")[0].strip()
    if not t or t in ("n/a", "na"):
        return None
    if "chance of" in t or "% chance" in t:
        return None
    return any(w in t for w in WET_WORDS)


def pbp_weather() -> dict:
    """{game_id: weather text} from the cached play-by-play files (first row of each game)."""
    out = {}
    for p in sorted(CACHE.glob("play_by_play_*.csv.gz")):
        with gzip.open(p, "rt", newline="") as fh:
            rd = csv.reader(fh)
            head = next(rd)
            gi, wi = head.index("game_id"), head.index("weather")
            for row in rd:
                if row[gi] not in out:
                    out[row[gi]] = row[wi]
    return out


def coverage(log=print) -> dict:
    games, st = read_games(), store()
    res = {}
    log("| Season | Played | Indoor | Outdoor | Read | Missing | Open roof | none | light | moderate | heavy | snow |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in SEASONS:
        c = {k: 0 for k in ("played", "indoor", "outdoor", "read", "missing", "open") + BANDS[1:]}
        for g in games:
            if int(g["season"]) != s or g.get("home_score") in ("", None, "NA"):
                continue
            c["played"] += 1
            b = band_of_game(g, st)
            if b == "indoor":
                c["indoor"] += 1
            elif g.get("roof") not in GW.FILLABLE_ROOFS:
                c["open"] += 1
            else:
                c["outdoor"] += 1
                c["read" if b != "unread" else "missing"] += 1
                if b != "unread":
                    c[b] += 1
        res[s] = c
        log(f"| {s} | " + " | ".join(str(c[k]) for k in ("played", "indoor", "outdoor", "read", "missing", "open")
                                     + BANDS[1:]) + " |")
    txt = pbp_weather()
    by_id = {g["game_id"]: g for g in games}
    tab = {}
    for gid, t in txt.items():
        g = by_id.get(gid)
        if g is None:
            continue
        b, w = band_of_game(g, st), text_wet(t)
        if b in ("indoor", "unread") or w is None:
            continue
        d = tab.setdefault(b, [0, 0])
        d[0] += 1
        d[1] += int(w)
    log("\n| Archive band | Games with a text | Text says rain or snow |\n|---|---|---|")
    for b in BANDS[1:]:
        n, w = tab.get(b, [0, 0])
        log(f"| {b} | {n} | {w} ({100 * w / n:.0f}%) |" if n else f"| {b} | 0 | |")
    res["text"] = tab
    both = [(rate(r), game_rate(r)) for r in st.values() if r.get("src") == "rain fill" and game_rate(r) is not None]
    if both:
        k_wet = [a >= TRACE for a, _ in both]
        g_wet = [b >= TRACE for _, b in both]
        res["hours"] = {"n": len(both), "kickoff_wet": sum(k_wet), "game_wet": sum(g_wet),
                        "both": sum(a and b for a, b in zip(k_wet, g_wet))}
        log(f"\nfour-hour games {len(both)}: wet in the kickoff hour {sum(k_wet)}, wet over the game {sum(g_wet)}, "
            f"both {res['hours']['both']}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "coverage.json").write_text(json.dumps(res, indent=1))
    return res


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bands"
    if cmd == "fill":
        fill()
    elif cmd == "coverage":
        coverage()
    else:
        import research_rain_score as RS
        getattr(RS, cmd)()


if __name__ == "__main__":
    main()
