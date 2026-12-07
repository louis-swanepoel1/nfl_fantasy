"""fs_facts_pbp.py: play-by-play role facts for the feature store (design: reports/foundation_design.md, 1.1 S4,
1.3, 1.5 "Play-by-play role detail", 3.5; job 5 of section 7).

One streaming pass a season over nflverse play-by-play (`.cache/pbp_raw/play_by_play_{s}.csv.gz`) turns about
49,000 plays into two small fact sources, both class `game` (known from the week after the game, `known=(s, w)`):

    pbp_player   one record per player-game with a target or a carry (pid, team, game_id, season, week + counts)
    pbp_team     one record per team-game on offence (team, opp, game_id, season, week + counts)

    season_pass(header, rows, season=None) -> {"player": [...], "team": [...]}   the pass itself (rows = lists)
    season_facts(season, cache_dir=None, fetch=False, log=None) -> dict | None    the pass, cached per season
    add(facts, seasons, cache_dir=None, fetch=False, positions=None, log=None)    both sources into a Facts
                                       (with `fetch`, the current season's file is refreshed when the stats
                                       hold a game it lacks: decision 7b)
    python scripts/fs_facts_pbp.py check 2025 [--no-cache]                       time, peak memory, counts

Counts (absent = 0; zeros are left out of a record to keep it small):
    targets   tgt; air yards tgt_ay over tgt_ay_n targets with air yards; depth tgt_beh (< 0), tgt_short (0-9),
              tgt_mid (10-19), tgt_deep (20+); location tgt_left / tgt_middle / tgt_right over tgt_loc_n;
              tgt_ez (air yards reach the goal line); tgt_i10, tgt_i5 (snap inside the 10 / the 5);
              tgt_3d (third or fourth down), tgt_2m (two-minute: 120 s or less left in the half),
              tgt_neu (neutral), tgt_trail (trailing by TRAIL_MARGIN+)
    carries   car; car_i10, car_i5, car_3d, car_2m, car_neu, car_trail; gap mix car_end, car_tackle, car_guard,
              car_mid over car_gap_n (carries with a run location)
    team      the same sums over the team's players, plus plays (pass and run plays), db (dropbacks), rush
              (designed runs: run plays that are not dropbacks), neu_db, neu_rush, pa (pass attempts, sacks out),
              pa_trail, plays_i10; at `add` time, from positions: rb_car, rb_tgt, rb1_car (the top back's carries).
              The team's `car` is every carry of decision 1, QB scrambles included: it is the denominator of
              fsg/role.py's `t_rb_car_sh`.

Decisions (the simplest reading where the design left a choice):
 1. Regular season only. A play counts when play_type is `pass` or `run` and it is not a two-point try; no_play
    (penalties), kneels, spikes and special teams are out. A target is a pass play with a receiver; a carry is a
    run play with a rusher (QB scrambles count as carries, as nflverse's stats do; kneels don't, so a QB's
    carries are below nflverse's by his kneels). Checked on 2025: targets equal nflverse's stats_player_week for
    every player-game, and carries for every non-QB.
 2. Neutral: win probability (`wp`, the offence's) between 0.20 and 0.80 and more than 120 s left in the half.
    Trailing: score differential at the snap <= -TRAIL_MARGIN (9, as `noise_reason.py`). Two-minute: 120 s or less
    left in the half (as research_rb's two-minute touches). Downs: third or fourth.
 3. End-zone target: air yards >= yards to the goal line. Inside-10 / inside-5: `yardline_100` <= 10 / 5.
 4. Run gaps: `run_location` middle -> car_mid, else `run_gap` end / tackle / guard; car_gap_n counts carries with
    any run location (scrambles mostly have none).
 5. Team codes are the store's (`fs_facts.team`: LAR -> LA, ...). The opponent is `defteam`.
 6. The RB group (rb_car, rb_tgt, rb1_car) needs positions, which play-by-play lacks: `add` takes `positions`
    ({pid: position} or {(game_id, pid): position}; the game's key wins). By default (`positions_from`) the position
    on his `player_stats` line of that game, i.e. as of that week; a carry without a stats line falls back to his
    latest `bio` position. Position RB only (FB out). Positions are attached at `add` time, so the per-season cache
    holds only what the file says.
 7. Cache: `.cache/fs_role/pbp_role_{season}.json.gz`, keyed by the source file's name, size and modified time and
    VERSION. A stale or unreadable cache is recomputed. This module writes only its own folder and, when fetching,
    the cache root's play_by_play_{season}.csv.gz; when a season has more than one file, the newest wins. A missing
    season is fetched only with `fetch=True`, through `sources.Fetcher`; offline (the default) it is skipped and
    reported.
 7b. Refresh, at game level: the current season (the latest in the facts' `player_stats`) is refetched (with
    `fetch=True`) when the stats hold a game of it that its file lacks (`missing_games`; nflverse publishes the
    play-by-play after the stats, and within a week: a file holding Thursday's game used to count as caught up
    until the next week's stats arrived, so Sunday's games read as having no play-by-play all week). At most one
    attempt every REFRESH_AGE seconds (2 hours), timed by the cache root's `play_by_play_{season}.refresh.json`
    (kept beside the file, so the Actions data cache carries both); a download whose bytes equal the old file's
    keeps the old modified time, so its cache key, the role pass and the store's stamps don't churn while nflverse
    simply hasn't published. Fast team-news builds load no facts and never fetch; full builds do. Finished seasons
    are never refetched. A season still behind is logged; fsg/role.py then reads the games play-by-play has
    published (a game it hasn't is not one of its games, `AsOf.published`) and nulls only true holes (its
    decision 2b).
 8. Facts stamps: `add` appends each season's cache key to `facts.stamps[season]`, so store parts rebuild when a
    season's play-by-play changes.
 9. Laterals are ignored (the original receiver or rusher keeps the play).
Standard library only.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_facts as FF  # noqa: E402
from sources import CACHE, NFLVERSE  # noqa: E402

VERSION = "fs_role_pbp-1"
TRAIL_MARGIN = 9
NEU_LO, NEU_HI = 0.20, 0.80
TWO_MIN = 120
PBP_URL = NFLVERSE + "/pbp/play_by_play_{season}.csv.gz"
FIRST = 2019
REFRESH_AGE = 2 * 3600     # decision 7b: the shortest gap between two refetch attempts

COLS = ("season_type", "season", "week", "game_id", "posteam", "defteam", "play_type", "two_point_attempt", "down",
        "yardline_100", "half_seconds_remaining", "wp", "score_differential", "qb_dropback", "pass_attempt", "sack",
        "air_yards", "pass_location", "run_location", "run_gap", "receiver_player_id", "rusher_player_id")
TGT_SITU = ("i10", "i5", "3d", "2m", "neu", "trail")
TEAM_EXTRA = ("plays", "db", "rush", "neu_db", "neu_rush", "pa", "pa_trail", "plays_i10")
SUM_FIELDS = ("tgt", "tgt_ay", "tgt_ay_n", "tgt_beh", "tgt_short", "tgt_mid", "tgt_deep", "tgt_left", "tgt_middle",
              "tgt_right", "tgt_loc_n", "tgt_ez") + tuple("tgt_" + s for s in TGT_SITU) + \
             ("car",) + tuple("car_" + s for s in TGT_SITU) + ("car_end", "car_tackle", "car_guard", "car_mid",
                                                               "car_gap_n")
RB_POS = frozenset({"RB"})


def _f(x):
    """A csv cell as a float, or None ("", "NA")."""
    if x is None or x == "" or x == "NA":
        return None
    try:
        return float(x)
    except ValueError:
        return None


def _bump(d, k, v=1):
    d[k] = d.get(k, 0) + v


def season_pass(header, rows, season=None) -> dict:
    """The one pass: play rows (lists, in `header`'s order) -> {"player": [records], "team": [records]}.
    `season` (optional) keeps only that season's rows. Streams: only per-game sums are held."""
    ix = {h: i for i, h in enumerate(header)}
    missing = [c for c in COLS if c not in ix]
    if missing:
        raise ValueError(f"play-by-play without {missing}")
    I = [ix[c] for c in COLS]
    players, teams = {}, {}
    for row in rows:
        (st, s, w, gid, pos, dfn, ptype, two, down, yl, hsr, wp, sd, dbk, patt, sack, ay, ploc, rloc, rgap, rec,
         rus) = (row[i] if i < len(row) else "" for i in I)
        if st != "REG" or ptype not in ("pass", "run") or two == "1" or not pos:
            continue
        s, w = int(_f(s)), int(_f(w))
        if season is not None and s != season:
            continue
        team, opp = FF.team(pos), FF.team(dfn)
        tk = (gid, team)
        T = teams.get(tk)
        if T is None:
            T = teams[tk] = {"season": s, "week": w, "game_id": gid, "team": team, "opp": opp}
        ylf, hs, wpf, sdf = _f(yl), _f(hsr), _f(wp), _f(sd)
        situ = []
        if ylf is not None and ylf <= 10:
            situ.append("i10")
            if ylf <= 5:
                situ.append("i5")
        if down in ("3", "4", "3.0", "4.0"):
            situ.append("3d")
        two_min = hs is not None and hs <= TWO_MIN
        if two_min:
            situ.append("2m")
        neutral = wpf is not None and NEU_LO <= wpf <= NEU_HI and hs is not None and not two_min
        if neutral:
            situ.append("neu")
        trailing = sdf is not None and sdf <= -TRAIL_MARGIN
        if trailing:
            situ.append("trail")
        dropback = dbk == "1"
        _bump(T, "plays")
        if ylf is not None and ylf <= 10:
            _bump(T, "plays_i10")
        if dropback:
            _bump(T, "db")
            if neutral:
                _bump(T, "neu_db")
        elif ptype == "run":
            _bump(T, "rush")
            if neutral:
                _bump(T, "neu_rush")
        if patt == "1" and sack != "1":
            _bump(T, "pa")
            if trailing:
                _bump(T, "pa_trail")
        if ptype == "pass" and rec and rec != "NA":
            pk = (gid, rec)
            P = players.get(pk)
            if P is None:
                P = players[pk] = {"season": s, "week": w, "game_id": gid, "team": team, "pid": rec}
            inc = {"tgt": 1}
            ayf = _f(ay)
            if ayf is not None:
                inc["tgt_ay"] = ayf
                inc["tgt_ay_n"] = 1
                inc["tgt_beh" if ayf < 0 else "tgt_short" if ayf < 10 else "tgt_mid" if ayf < 20 else "tgt_deep"] = 1
                if ylf is not None and ayf >= ylf:
                    inc["tgt_ez"] = 1
            if ploc in ("left", "middle", "right"):
                inc["tgt_" + ploc] = 1
                inc["tgt_loc_n"] = 1
            for x in situ:
                inc["tgt_" + x] = 1
            for k, v in inc.items():
                _bump(P, k, v)
                _bump(T, k, v)
        elif ptype == "run" and rus and rus != "NA":
            pk = (gid, rus)
            P = players.get(pk)
            if P is None:
                P = players[pk] = {"season": s, "week": w, "game_id": gid, "team": team, "pid": rus}
            inc = {"car": 1}
            if rloc in ("left", "middle", "right"):
                inc["car_gap_n"] = 1
                if rloc == "middle":
                    inc["car_mid"] = 1
                elif rgap in ("end", "tackle", "guard"):
                    inc["car_" + rgap] = 1
            for x in situ:
                inc["car_" + x] = 1
            for k, v in inc.items():
                _bump(P, k, v)
                _bump(T, k, v)
    key = lambda r: (r["season"], r["week"], r["game_id"], r["team"], r.get("pid", ""))  # noqa: E731
    for r in teams.values():
        if "tgt_ay" in r:
            r["tgt_ay"] = round(r["tgt_ay"], 3)
    for r in players.values():
        if "tgt_ay" in r:
            r["tgt_ay"] = round(r["tgt_ay"], 3)
    return {"player": sorted(players.values(), key=key), "team": sorted(teams.values(), key=key)}


def pass_dicts(plays, season=None) -> dict:
    """`season_pass` over plays given as dicts (tests, synthetic leagues): missing columns are empty."""
    plays = list(plays)
    return season_pass(list(COLS), ([str(p.get(c, "")) if p.get(c) is not None else "" for c in COLS]
                                    for p in plays), season)


def pass_file(path, season=None) -> dict:
    """`season_pass` streaming a .csv or .csv.gz file."""
    path = Path(path)
    opener = (lambda: io.TextIOWrapper(gzip.open(path, "rb"), newline="")) if path.suffix == ".gz" \
        else (lambda: path.open(newline=""))
    with opener() as fh:
        rd = csv.reader(fh)
        header = next(rd, [])
        return season_pass(header, rd, season)


# ---------------------------------------------------------------------------------------------- files and cache
def _download(season, d: Path, log=None) -> bool:
    """Fetch the season's file into the cache root through `sources.Fetcher` (always a fresh download)."""
    try:
        from sources import Fetcher
        Fetcher(d)._csv(None, PBP_URL.format(season=season), max_age=0)
    except UnicodeDecodeError:
        pass   # the Fetcher writes the gzip as served, then tries to read it as text: the file is fine
    except Exception as e:  # noqa: BLE001  (404 or no network: the season is absent)
        if log:
            log(f"play-by-play {season}: {e}")
        return False
    return (d / f"play_by_play_{season}.csv.gz").exists()


def source_path(season, cache_dir=None, fetch=False, log=None) -> Path | None:
    """The season's play-by-play file in the cache (pbp_raw/ or the cache root; the newest when both), fetched when
    `fetch` and absent."""
    d = Path(cache_dir or CACHE)
    found = [p for p in (d / "pbp_raw" / f"play_by_play_{season}.csv.gz", d / f"play_by_play_{season}.csv.gz",
                         d / f"play_by_play_{season}.csv") if p.exists()]
    if found:
        return max(found, key=lambda p: p.stat().st_mtime)
    if not fetch or not _download(season, d, log):
        return None
    return d / f"play_by_play_{season}.csv.gz"


def last_week(d: dict) -> int:
    """The latest week in a season's pass (0 when empty)."""
    return max((r["week"] for r in d.get("team", ())), default=0)


def missing_games(d: dict | None, games) -> set:
    """Decision 7b: the games in `games` (game ids the stats hold) that a season's pass has no team record of."""
    have = {r["game_id"] for r in (d or {}).get("team", ())}
    return {g for g in games if g and g not in have}


def _sha(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def refresh_mark(season, cache_dir=None) -> Path:
    return Path(cache_dir or CACHE) / f"play_by_play_{season}.refresh.json"


def refresh(season, missing=(), cache_dir=None, log=None, now=None) -> bool:
    """Decision 7b: refetch the season's file unless the last attempt (or the cache root's copy) is younger than
    REFRESH_AGE. True when the file changed."""
    d = Path(cache_dir or CACHE)
    root = d / f"play_by_play_{season}.csv.gz"
    mark = refresh_mark(season, d)
    now = time.time() if now is None else now
    last = root.stat().st_mtime if root.exists() else None
    try:
        last = max(x for x in (last, float(json.loads(mark.read_text())["attempted"])) if x is not None)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if last is not None and now - last < REFRESH_AGE:
        return False
    old = (root.stat().st_mtime, _sha(root)) if root.exists() else None
    if log:
        log(f"play-by-play {season}: refetching ({len(missing)} played games without it)")
    try:
        mark.write_text(json.dumps({"attempted": now, "missing": len(missing)}))
    except OSError:
        pass
    if not _download(season, d, log):
        return False
    if old and _sha(root) == old[1]:
        os.utime(root, (old[0], old[0]))     # unchanged: keep its cache key (and the role pass) as they were
        if log:
            log(f"play-by-play {season}: unchanged (nflverse hasn't published those games yet)")
        return False
    return True


def _src_key(p: Path) -> dict:
    st = p.stat()
    return {"name": p.name, "size": st.st_size, "mtime": int(st.st_mtime), "version": VERSION}


def cache_path(season, cache_dir=None) -> Path:
    return Path(cache_dir or CACHE) / "fs_role" / f"pbp_role_{season}.json.gz"


def season_facts(season, cache_dir=None, fetch=False, log=None, use_cache=True, need_games=None) -> dict | None:
    """{"key": source key, "player": [...], "team": [...]} for one season, from the role cache when its key matches
    the source file, else from one pass (then cached). None when the season's file is absent. `need_games` (the
    current season's game ids in the stats): with `fetch`, a file lacking one of them is refreshed (decision 7b)."""
    d = _season_facts(season, cache_dir, fetch, log, use_cache)
    if need_games and d is not None:
        miss = missing_games(d, need_games)
        if miss and fetch and refresh(season, miss, cache_dir, log):
            d = _season_facts(season, cache_dir, False, log, use_cache)
            miss = missing_games(d, need_games)
        if log and miss:
            log(f"play-by-play {season}: {len(miss)} played games without it yet (to Week {last_week(d)}); "
                "they are not its games until it publishes them")
    return d


def _season_facts(season, cache_dir, fetch, log, use_cache):
    src = source_path(season, cache_dir, fetch, log)
    if src is None:
        return None
    key = _src_key(src)
    cp = cache_path(season, cache_dir)
    if use_cache and cp.exists():
        try:
            with gzip.open(cp, "rt") as fh:
                d = json.load(fh)
            if d.get("key") == key:
                return d
        except (OSError, ValueError):
            pass
    d = pass_file(src, int(season))
    d["key"] = key
    cp.parent.mkdir(parents=True, exist_ok=True)
    tmp = cp.with_name(cp.name + f".tmp{os.getpid()}")
    with open(tmp, "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            gz.write(json.dumps(d, separators=(",", ":"), sort_keys=True).encode())
    tmp.replace(cp)
    return d


# ---------------------------------------------------------------------------------------------- into the store
def positions_from(facts) -> dict:
    """Decision 6: {(game_id, pid): position on his player_stats line of that game} plus {pid: latest bio
    position} for carries without a stats line."""
    out = {}
    for r in facts.rows("bio"):
        p = r.get("position")
        if r.get("pid") and isinstance(p, str):
            out[r["pid"]] = p
    for r in facts.rows("player_stats"):
        p = r.get("position")
        if r.get("pid") and r.get("game_id") and isinstance(p, str):
            out[(r["game_id"], r["pid"])] = p
    return out


def _pos(positions, r):
    return positions.get((r["game_id"], r["pid"])) or positions.get(r["pid"])


def latest_played(facts) -> tuple | None:
    """(season, week) of the latest player_stats line in the facts, or None."""
    return max((r["known"] for r in facts.rows("player_stats")), default=None)


def stats_games(facts, season) -> set:
    """The game ids of `season` with a player_stats line (decision 7b's yardstick)."""
    return {r["game_id"] for r in facts.rows("player_stats") if r.get("season") == season and r.get("game_id")}


def rb_group(players: list, teams: list, positions: dict) -> list:
    """Team records with rb_car, rb_tgt and rb1_car (the top back's carries) from the player records."""
    agg = {}
    for r in players:
        if _pos(positions, r) in RB_POS:
            a = agg.setdefault((r["game_id"], r["team"]), [0, 0, 0])
            a[0] += r.get("car", 0)
            a[1] += r.get("tgt", 0)
            a[2] = max(a[2], r.get("car", 0))
    out = []
    for t in teams:
        t = dict(t)
        a = agg.get((t["game_id"], t["team"]))
        if a:
            for k, v in zip(("rb_car", "rb_tgt", "rb1_car"), a):
                if v:
                    t[k] = v
        out.append(t)
    return out


def records(d: dict, positions: dict) -> tuple[list, list]:
    """(pbp_player, pbp_team) fact records (known = the game's own week; class game) from a season's pass."""
    pl = [dict(r, known=(r["season"], r["week"])) for r in d["player"]]
    tm = [dict(r, known=(r["season"], r["week"])) for r in rb_group(d["player"], d["team"], positions)]
    return pl, tm


def add(facts, seasons, cache_dir=None, fetch=False, positions=None, log=None, timings=None):
    """Add `pbp_player` and `pbp_team` (class game) for `seasons` through `fs_facts.add` (the guarded add). Returns
    the seasons that had no play-by-play. `timings` (a dict) receives {season: seconds}."""
    positions = positions if positions is not None else positions_from(facts)
    cur = latest_played(facts)
    pl, tm, absent = [], [], []
    for s in sorted({int(x) for x in seasons}):
        t0 = time.time()
        d = season_facts(s, cache_dir, fetch, log, need_games=stats_games(facts, s) if cur and cur[0] == s else None)
        if timings is not None:
            timings[s] = time.time() - t0
        if d is None:
            absent.append(s)
            continue
        a, b = records(d, positions)
        pl += a
        tm += b
        tag = hashlib.sha1(json.dumps(d["key"], sort_keys=True).encode()).hexdigest()[:10]
        facts.stamps[s] = f"{facts.stamps.get(s, '')}+pbp:{tag}"
    FF.add(facts, "pbp_player", "game", pl)
    FF.add(facts, "pbp_team", "game", tm)
    return absent


def add_dicts(facts, plays, positions):
    """Tests: the pass over play dicts, added as `add` does (no cache, no stamps)."""
    pl, tm = records(pass_dicts(plays), positions)
    FF.add(facts, "pbp_player", "game", pl)
    FF.add(facts, "pbp_team", "game", tm)
    return facts


def main(argv=None):
    import argparse
    import resource
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("seasons", nargs="+", type=int)
    ap.add_argument("--no-cache", action="store_true", help="run the pass even when the role cache is fresh")
    ap.add_argument("--fetch", action="store_true", help="fetch a missing season through sources.Fetcher")
    a = ap.parse_args(argv)
    for s in a.seasons:
        t0 = time.time()
        d = season_facts(s, fetch=a.fetch, log=print, use_cache=not a.no_cache)
        dt_ = time.time() - t0
        if d is None:
            print(f"{s}: no play-by-play in the cache")
            continue
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        weeks = sorted({r["week"] for r in d["team"]})
        print(f"{s}: {dt_:.1f} s, peak {rss:.0f} MB; {len(d['player'])} player-games, {len(d['team'])} team-games, "
              f"weeks {weeks[0]}-{weeks[-1]} ({len(weeks)}); targets {sum(r.get('tgt', 0) for r in d['team'])}, "
              f"carries {sum(r.get('car', 0) for r in d['team'])}")


if __name__ == "__main__":
    main()
