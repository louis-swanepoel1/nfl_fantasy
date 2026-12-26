"""fs_facts_scheme.py: defensive scheme, charting and play-caller facts for the feature store (design:
reports/foundation_design.md 1.1 S13-S15, section 2, 3.5; job 7 of section 7).

One streaming pass a season joins nflverse play-by-play (`.cache/pbp_raw/` or the cache root) to nflverse
participation (`pbp_participation_{s}.csv`, 2018-2025) and FTN charting (`ftn_charting_{s}.csv`, 2022+) on
(game id, play id) and keeps compact counts. The play-caller list (`all_playcallers.csv`) is read as it is.

Sources (class, known):
    scheme_pbp_def      game          (s, w)   per defense-game, from play-by-play alone (live every season): what
                                               the defense allows on dropbacks (attempts, completions, completion
                                               probability, YAC, air yards, deep/behind/middle targets, sacks,
                                               scrambles, yards, EPA)
    scheme_part_def     season_after  (s, 99)  per defense-game, participation: man/zone labels, shells (Cover 0, 1,
                                               2, 3, 4, 6, 2-man), pass rushers, box count, defensive personnel
    scheme_part_off     season_after  (s, 99)  per offence-game: dropbacks, offensive personnel groupings
    scheme_part_player  season_after  (s, 99)  per player-game: route-snaps (on the field on a dropback) by the
                                               defense's coverage, targets (all, and by coverage and shell), PPR points by coverage and shell,
                                               targeted-route mix; as passer: attempts and yards by coverage,
                                               dropbacks and sacks against 5+ rushers
    scheme_oracle_def   game          (s, w)   the coverage counts of scheme_part_def as if published weekly. Read
                                               only by the oracle columns (usable = false) and nothing else
    scheme_ftn_def      ftn           (s, w)   per defense-game, FTN: charted dropbacks, blitzes, four-man rushes,
                                               box counts (light <= 6, heavy >= 8)
    scheme_ftn_off      ftn           (s, w)   per offence-game, FTN: play action, screens, out of pocket (per
                                               dropback); motion, RPO, no huddle, shotgun (per play)
    scheme_ftn_player   ftn           (s, w)   per receiver-game, FTN: charted targets, catchable, contested,
                                               created receptions, drops
    callers             pregame       (s, w)   per team-game: defensive and offensive play caller and head coach;
                                               utc = kickoff - 24 h (a change of caller is announced days ahead)

    pass_season(pbp_path, season, part_path=None, ftn_path=None) -> dict       the pass itself
    season_facts(season, cache_dir=None, fetch=False, log=None) -> dict | None  the pass, cached per season
    add(facts, seasons, cache_dir=None, fetch=False, log=None) -> dict          every source into a Facts
    callers_rows(head, rows, games) -> list                                     the play-caller records
    python scripts/fs_facts_scheme.py check 2025 [--fetch]                      time, peak memory, counts
    python scripts/fs_facts_scheme.py quality 2023 2024 2025                    the estimate's out-of-sample quality

Decisions (the simplest reading where the design left a choice):
 1. Plays: regular season, play_type pass or run (no two-point tries, no aborted plays). A dropback is
    qb_dropback = 1; an attempt is pass_attempt = 1 without a sack; a target is an attempt with a receiver. PPR
    points of a target: complete x (1 + 0.1 x yards gained) + 6 x pass touchdown (league scoring is full PPR).
 2. Coverage labels: man = MAN_COVERAGE, zone = ZONE_COVERAGE (others and blanks are unlabelled); single-high =
    Cover 0, 1, 3; two-high = Cover 2, 2-man, 4, 6; the shell denominator is plays with one of those seven (prevent,
    Cover 9, combo, blown and blanks are out: Cover 9 and combo exist only from 2023, a label change). Blitz in
    participation = 5+ pass rushers on a dropback; four-man rush = exactly 4. Box: light <= 6, heavy >= 8 (all
    plays with a count). Defensive personnel: base <= 4 DBs, nickel 5, dime 6+ (DBs: DB, CB, S, FS, SS; from 2023
    the file names positions in detail). Offensive groupings: backs (RB + FB) then tight ends: 11, 12, 21, 13, 10,
    other.
 3. Route-snap: a player listed in `offense_players` on a dropback (participation has no route participation; this
    is route_share.py's stand-in). Targeted route groups (participation `route`): deep GO, POST, CORNER, WHEEL;
    short HITCH, FLAT, SCREEN, SLANT, ANGLE; in-breaking IN, SLANT, POST, CROSS, ANGLE; out-breaking OUT, CORNER,
    FLAT, WHEEL. A route can sit in two groups (depth and direction are separate questions).
 4. Participation is known after its season (class season_after, known = (s, 99)): no row of season s ever sees
    season s's participation, in the backtest as live. 2026 is not published (a 404 on 5 Dec 2026); nflverse
    published 2025 on 10 Feb 2026. `scheme_oracle_def` is the one exception, a diagnostic only.
 5. FTN: known = (s, w) (the next week, as `game`). The longer lag of a Thursday game or one within 3 days of the
    previous week's last game (week w - 1 not yet usable) depends on the row's game, so the feature module applies
    it (fsg/scheme.py decision 4). Live, FTN's `date_pulled` is kept per game as `pulled` (the live job may check it
    against kickoff). Charted defensive dropbacks need 3-11 pass rushers (as blitz.py).
 6. Play callers: one record per REG team-game of the list, the team mapped to the store's code of that game's side
    (the list writes LV for 2018-19 Oakland games). The row's own game's caller is visible from kickoff - 24 h.
    The list's 2026 weeks ahead are carried forward by its keeper; when it can't be fetched live, the feature
    module falls back to the team's last visible game's caller (the owner's rule). How much the 24 h rule can
    leak: in 2018-26 the list's defensive caller changes within a team-season 25 times and the offensive caller 50
    times; 9 of the 25 defensive changes fall in a team-season with a head-coach change (6 in the same week). So
    at most about 75 team-game rows (the first game after each change) could carry a change that was not
    knowable 24 h before kickoff; most are announced days ahead.
 7. Team codes: play-by-play's, through fs_facts.team (LAR -> LA, ...).
 8. Cache: `.cache/fs_scheme/scheme_{season}.json.gz`, keyed by each source file's name, size and modified time
    and VERSION; a stale or unreadable cache is recomputed. Files are fetched only with `fetch`, through
    sources.Fetcher (play-by-play through fs_facts_pbp.source_path).
 9. Zero counts are left out of a record (absent = 0).
Standard library only.
"""
from __future__ import annotations

import csv
import datetime as _dt
import gzip
import hashlib
import io
import json
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_facts as FF  # noqa: E402
import fs_facts_pbp as FP  # noqa: E402
from sources import CACHE  # noqa: E402

VERSION = "fs_scheme-3"
RELEASES = "https://github.com/nflverse/nflverse-data/releases/download"
PART_URL = RELEASES + "/pbp_participation/pbp_participation_{season}.csv"
FTN_URL = RELEASES + "/ftn_charting/ftn_charting_{season}.csv"
CALLERS_URL = "https://raw.githubusercontent.com/samhoppen/NFL_public/main/data/all_playcallers.csv"
PART_FIRST, FTN_FIRST, CALLERS_FIRST = 2018, 2022, 2018
CALLER_LEAD = _dt.timedelta(hours=24)
SEASON_AFTER_WEEK = 99

SHELLS = {"COVER_0": "c0", "COVER_1": "c1", "COVER_2": "c2", "COVER_3": "c3", "COVER_4": "c4", "COVER_6": "c6",
          "2_MAN": "c2man"}
SINGLE_HIGH = frozenset({"c0", "c1", "c3"})
ROUTE_GROUPS = {"deep": {"GO", "POST", "CORNER", "WHEEL"}, "short": {"HITCH", "FLAT", "SCREEN", "SLANT", "ANGLE"},
                "in": {"IN", "SLANT", "POST", "CROSS", "ANGLE"}, "out": {"OUT", "CORNER", "FLAT", "WHEEL"}}
SOURCES = {"scheme_pbp_def": "game", "scheme_part_def": "season_after", "scheme_part_off": "season_after",
           "scheme_part_player": "season_after", "scheme_oracle_def": "game", "scheme_ftn_def": "ftn",
           "scheme_ftn_off": "ftn", "scheme_ftn_player": "ftn", "callers": "pregame"}
ORACLE_FIELDS = ("lab", "man", "sh_n", "sh1")


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _i(x):
    v = _f(x)
    return int(v) if v is not None else None


def _true(x) -> bool:
    return x in ("1", "1.0", "TRUE", "True", "true")


def _inc(d, k, v=1):
    if v:
        d[k] = d.get(k, 0) + v


def _clean(d):
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items() if v not in (0, 0.0, None)}


# ---------------------------------------------------------------------------------------------- play-by-play
PBP_COLS = ("game_id", "play_id", "season_type", "week", "posteam", "defteam", "play_type", "two_point_attempt",
            "aborted_play", "qb_dropback", "pass_attempt", "sack", "qb_scramble", "complete_pass", "yards_gained",
            "pass_touchdown", "air_yards", "yards_after_catch", "cp", "pass_location", "receiver_player_id",
            "passer_player_id", "epa", "interception")


def _pid(play_id) -> str:
    return str(play_id).split(".")[0]


def read_pbp(lines, season=None):
    """Play-by-play csv lines -> ({(game_id, play_id): play}, {(game_id, defteam): pbp_def counts}).
    A play is (week, off, def, dropback, attempt, sack, receiver, passer, ppr points, yards)."""
    rd = csv.reader(lines)
    head = next(rd)
    h = {k: head.index(k) for k in PBP_COLS if k in head}
    g = lambda row, k: row[h[k]] if k in h and h[k] < len(row) else ""  # noqa: E731
    plays, dg = {}, {}
    for row in rd:
        if g(row, "season_type") not in ("REG", "") or g(row, "play_type") not in ("pass", "run"):
            continue
        if _true(g(row, "two_point_attempt")) or _true(g(row, "aborted_play")):
            continue
        gid, off, dfn = g(row, "game_id"), FF.team(g(row, "posteam")), FF.team(g(row, "defteam"))
        if not (gid and off and dfn):
            continue
        if season is not None and not gid.startswith(f"{season}_"):
            continue
        wk = _i(g(row, "week")) or int(gid.split("_")[1])
        db, sack = _true(g(row, "qb_dropback")), _true(g(row, "sack"))
        att = _true(g(row, "pass_attempt")) and not sack
        rec = g(row, "receiver_player_id") if att else ""
        rec = rec if rec and rec != "NA" else None
        passer = g(row, "passer_player_id")
        passer = passer if passer and passer != "NA" else None
        comp = _true(g(row, "complete_pass"))
        yds = _f(g(row, "yards_gained")) or 0.0
        pts = (1.0 + 0.1 * yds if comp else 0.0) + (6.0 if _true(g(row, "pass_touchdown")) else 0.0)
        plays[(gid, _pid(g(row, "play_id")))] = (wk, off, dfn, db, att, sack, rec, passer, round(pts, 2), yds)
        if not db:
            continue
        c = dg.setdefault((gid, dfn), {"game_id": gid, "team": dfn, "opp": off, "week": wk})
        _inc(c, "db")
        epa = _f(g(row, "epa"))
        if epa is not None:
            _inc(c, "epa", epa)
            _inc(c, "epa_n")
        if sack:
            _inc(c, "sack")
        if _true(g(row, "qb_scramble")):
            _inc(c, "scr")
        if not att:
            continue
        _inc(c, "att")
        _inc(c, "yds", yds)
        _inc(c, "int", int(_true(g(row, "interception"))))
        if comp:
            _inc(c, "cmp")
            yac = _f(g(row, "yards_after_catch"))
            if yac is not None:
                _inc(c, "yac", yac)
                _inc(c, "yac_n")
        cp = _f(g(row, "cp"))
        if cp is not None:
            _inc(c, "cp", cp)
            _inc(c, "cp_n")
            _inc(c, "cp_cmp", int(comp))
        ay = _f(g(row, "air_yards"))
        if ay is not None:
            _inc(c, "ay_n")
            _inc(c, "ay", ay)
            _inc(c, "deep", int(ay >= 20))
            _inc(c, "beh", int(ay < 0))
        loc = g(row, "pass_location")
        if loc in ("left", "middle", "right"):
            _inc(c, "loc_n")
            _inc(c, "mid", int(loc == "middle"))
    for c in dg.values():
        for k in ("epa", "yds", "yac", "cp", "ay"):
            if k in c:
                c[k] = round(c[k], 3)
    return plays, dg


# ---------------------------------------------------------------------------------------------- participation
def _personnel(text, kind=None):
    """'1 RB, 1 TE, 3 WR' -> {'RB': 1, 'TE': 1, 'WR': 3}."""
    out = {}
    for part in (text or "").split(","):
        bits = part.strip().split(" ")
        if len(bits) == 2 and bits[0].isdigit():
            out[bits[1]] = int(bits[0])
    return out


DB_POS = ("DB", "CB", "S", "FS", "SS", "SAF")


def _off_group(text) -> str | None:
    p = _personnel(text, "off")
    if "RB" not in p and "TE" not in p and "WR" not in p:
        return None
    g = f"{p.get('RB', 0) + p.get('FB', 0)}{p.get('TE', 0)}"
    return g if g in ("11", "12", "21", "13", "10") else "oth"


def read_participation(lines, plays):
    """Participation csv lines joined to `plays` -> (def counts, off counts, player counts), keyed by game."""
    dg, og, pg = {}, {}, {}
    for r in csv.DictReader(lines):
        p = plays.get((r.get("nflverse_game_id"), _pid(r.get("play_id"))))
        if p is None:
            continue
        wk, off, dfn, db, att, sack, rec, passer, pts, yds = p
        gid = r["nflverse_game_id"]
        d = dg.setdefault((gid, dfn), {"game_id": gid, "team": dfn, "opp": off, "week": wk})
        o = og.setdefault((gid, off), {"game_id": gid, "team": off, "opp": dfn, "week": wk})
        mz = (r.get("defense_man_zone_type") or "").upper()
        cov = "man" if mz.startswith("MAN") else "zone" if mz.startswith("ZONE") else None
        shell = SHELLS.get((r.get("defense_coverage_type") or "").upper())
        hi = None if shell is None else ("sh1" if shell in SINGLE_HIGH else "sh2")
        box = _i(r.get("defenders_in_box"))
        if box:
            _inc(d, "box_n")
            _inc(d, "box_l", int(box <= 6))
            _inc(d, "box_h", int(box >= 8))
        dp = _personnel(r.get("defense_personnel"), "def")
        ndb = sum(dp.get(k, 0) for k in DB_POS)
        if ndb:
            _inc(d, "pers_n")
            _inc(d, "nickel", int(ndb == 5))
            _inc(d, "dime", int(ndb >= 6))
        grp = _off_group(r.get("offense_personnel"))
        if grp:
            _inc(o, "pers_n")
            _inc(o, "p" + grp)
        if not db:
            continue
        _inc(o, "db")
        rush = _i(r.get("number_of_pass_rushers"))
        if rush:
            _inc(d, "rush_n")
            _inc(d, "rush4", int(rush == 4))
            _inc(d, "blitz", int(rush >= 5))
        if cov:
            _inc(d, "lab")
            _inc(d, "man", int(cov == "man"))
        if shell:
            _inc(d, "sh_n")
            _inc(d, shell)
            _inc(d, "sh1", int(hi == "sh1"))
        for pid in (r.get("offense_players") or "").split(";"):
            pid = pid.strip()
            if not pid:
                continue
            q = pg.setdefault((gid, pid), {"game_id": gid, "pid": pid, "team": off, "opp": dfn, "week": wk})
            _inc(q, "rt")
            if cov:
                _inc(q, "rt_" + cov)
            if hi:
                _inc(q, "rt_" + hi)
        if rec:
            q = pg.setdefault((gid, rec), {"game_id": gid, "pid": rec, "team": off, "opp": dfn, "week": wk})
            _inc(q, "tgt")
            for lab in (cov, hi):
                if lab:
                    _inc(q, "tgt_" + lab)
                    _inc(q, "pts_" + lab, pts)
            route = (r.get("route") or "").upper()
            if route:
                _inc(q, "r_n")
                for name, members in ROUTE_GROUPS.items():
                    _inc(q, "r_" + name, int(route in members))
        if passer:
            q = pg.setdefault((gid, passer), {"game_id": gid, "pid": passer, "team": off, "opp": dfn, "week": wk})
            _inc(q, "qdb")
            _inc(q, "qsk", int(sack))
            if rush and rush >= 5:
                _inc(q, "qdb_bl")
                _inc(q, "qsk_bl", int(sack))
            if att and cov:
                _inc(q, "qatt_" + cov)
                _inc(q, "qyds_" + cov, yds)
    for q in pg.values():
        for k in [k for k in q if k.startswith(("pts_", "qyds_"))]:
            q[k] = round(q[k], 2)
    return dg, og, pg


# ---------------------------------------------------------------------------------------------- FTN
def read_ftn(lines, plays):
    """FTN charting csv lines joined to `plays` -> (def counts, off counts, receiver counts), keyed by game."""
    dg, og, pg = {}, {}, {}
    for r in csv.DictReader(lines):
        p = plays.get((r.get("nflverse_game_id"), _pid(r.get("nflverse_play_id"))))
        if p is None:
            continue
        wk, off, dfn, db, att, sack, rec, passer, pts, yds = p
        gid = r["nflverse_game_id"]
        pulled = (r.get("date_pulled") or "")[:19]
        d = dg.setdefault((gid, dfn), {"game_id": gid, "team": dfn, "opp": off, "week": wk})
        o = og.setdefault((gid, off), {"game_id": gid, "team": off, "opp": dfn, "week": wk})
        for x in (d, o):
            if pulled > x.get("pulled", ""):
                x["pulled"] = pulled
        _inc(o, "plays")
        _inc(o, "motion", int(_true(r.get("is_motion"))))
        _inc(o, "rpo", int(_true(r.get("is_rpo"))))
        _inc(o, "nohuddle", int(_true(r.get("is_no_huddle"))))
        _inc(o, "shotgun", int((r.get("qb_location") or "") == "S"))
        box = _i(r.get("n_defense_box"))
        if box:
            _inc(d, "box_n")
            _inc(d, "box_l", int(box <= 6))
            _inc(d, "box_h", int(box >= 8))
        if not db:
            continue
        _inc(o, "db")
        _inc(o, "pa", int(_true(r.get("is_play_action"))))
        _inc(o, "screen", int(_true(r.get("is_screen_pass"))))
        _inc(o, "oop", int(_true(r.get("is_qb_out_of_pocket"))))
        rush = _i(r.get("n_pass_rushers")) or 0
        if 3 <= rush <= 11:
            _inc(d, "db")
            _inc(d, "blitz", int((_i(r.get("n_blitzers")) or 0) > 0))
            _inc(d, "rush4", int(rush == 4))
        if rec:
            q = pg.setdefault((gid, rec), {"game_id": gid, "pid": rec, "team": off, "opp": dfn, "week": wk})
            _inc(q, "tgt")
            _inc(q, "catchable", int(_true(r.get("is_catchable_ball"))))
            _inc(q, "contested", int(_true(r.get("is_contested_ball"))))
            _inc(q, "created", int(_true(r.get("is_created_reception"))))
            _inc(q, "drop", int(_true(r.get("is_drop"))))
    return dg, og, pg


# ---------------------------------------------------------------------------------------------- the pass
def _open_text(p: Path):
    p = Path(p)
    if p.suffix == ".gz":
        return io.TextIOWrapper(gzip.open(p, "rb"), newline="")
    return p.open(newline="")


def pass_season(pbp_path, season, part_path=None, ftn_path=None) -> dict:
    """{"season", "pbp_def", "part_def"|None, "part_off", "part_player", "ftn_def"|None, "ftn_off", "ftn_player"}:
    lists of compact records (decision 9), sorted by game and team/player."""
    with _open_text(pbp_path) as fh:
        plays, pdef = read_pbp(fh, season)
    out = {"season": int(season), "pbp_def": _sorted(pdef), "part_def": None, "part_off": None,
           "part_player": None, "ftn_def": None, "ftn_off": None, "ftn_player": None}
    if part_path is not None:
        with _open_text(part_path) as fh:
            a, b, c = read_participation(fh, plays)
        out.update(part_def=_sorted(a), part_off=_sorted(b), part_player=_sorted(c))
    if ftn_path is not None:
        with _open_text(ftn_path) as fh:
            a, b, c = read_ftn(fh, plays)
        out.update(ftn_def=_sorted(a), ftn_off=_sorted(b), ftn_player=_sorted(c))
    del plays
    return out


def _sorted(d: dict) -> list:
    return [_keep_ids(v) for _, v in sorted(d.items())]


def _keep_ids(v: dict) -> dict:
    ids = {k: v[k] for k in ("game_id", "team", "opp", "pid", "week", "pulled") if k in v}
    return {**ids, **_clean({k: x for k, x in v.items() if k not in ids})}


def source_files(season, cache_dir=None, fetch=False, log=None) -> dict:
    """{"pbp", "part", "ftn"}: paths in the cache (None when absent); fetched through sources.Fetcher when `fetch`."""
    d = Path(cache_dir or CACHE)
    out = {"pbp": FP.source_path(season, d, fetch, log)}
    for k, url, first in (("part", PART_URL, PART_FIRST), ("ftn", FTN_URL, FTN_FIRST)):
        out[k] = None
        if season < first:
            continue
        name = url.rsplit("/", 1)[-1].format(season=season)
        p = d / name
        if not p.exists() and fetch:
            _fetch(url.format(season=season), d, log)
        out[k] = p if p.exists() else None
    return out


def _fetch(url, d: Path, log=None) -> bool:
    try:
        from sources import Fetcher
        Fetcher(d)._csv(None, url, max_age=float("inf"), where=lambda r: False)   # cached as served, nothing kept
        return True
    except Exception as e:  # noqa: BLE001  (404: not published; recorded by the caller)
        if log:
            log(f"missing {url.rsplit('/', 1)[-1]}: {e}")
        return False


def _key(files: dict) -> dict:
    out = {"version": VERSION}
    for k, p in files.items():
        if p is not None:
            st = p.stat()
            out[k] = [p.name, st.st_size, int(st.st_mtime)]
    return out


def cache_path(season, cache_dir=None) -> Path:
    return Path(cache_dir or CACHE) / "fs_scheme" / f"scheme_{season}.json.gz"


def season_facts(season, cache_dir=None, fetch=False, log=None, use_cache=True) -> dict | None:
    """The season's pass, from `.cache/fs_scheme` when its key matches the source files, else run and cached.
    None without play-by-play."""
    files = source_files(season, cache_dir, fetch, log)
    if files["pbp"] is None:
        return None
    key = _key(files)
    cp = cache_path(season, cache_dir)
    if use_cache and cp.exists():
        try:
            with gzip.open(cp, "rt") as fh:
                d = json.load(fh)
            if d.get("key") == key:
                return d
        except (OSError, ValueError):
            pass
    d = pass_season(files["pbp"], int(season), files["part"], files["ftn"])
    d["key"] = key
    cp.parent.mkdir(parents=True, exist_ok=True)
    tmp = cp.with_name(cp.name + f".tmp{os.getpid()}")
    with open(tmp, "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            gz.write(json.dumps(d, separators=(",", ":"), sort_keys=True).encode())
    tmp.replace(cp)
    return d


# ---------------------------------------------------------------------------------------------- play callers
ALIAS = {"LV": ("OAK",), "LAC": ("SD",), "LA": ("STL", "LAR")}


def callers_rows(head, rows, games: "FF.Games", first=CALLERS_FIRST) -> list:
    """The play-caller list -> `callers` records (decision 6): REG games only, the store's team code. Each is
    dated kickoff - 24 h; at most about 75 rows of 2018-26 (the first game after one of 25 defensive and 50
    offensive mid-season changes) could carry a change not knowable by then (decision 6)."""
    if not head:
        return []
    h = {k: i for i, k in enumerate(head)}
    out = []
    for row in rows:
        try:
            s = int(row[h["season"]])
        except (ValueError, IndexError):
            continue
        if s < first:
            continue
        g = games.by_id.get(row[h["game_id"]])
        if g is None or "_ko" not in g:
            continue
        t = FF.team(row[h["team"]])
        sides = (FF.team(g["home_team"]), FF.team(g["away_team"]))
        if t not in sides:
            t = next((x for x in sides if x in ALIAS.get(t, ())), None)
            if t is None:
                continue
        rec = {"known": (s, int(g["week"])), "utc": FF.iso(g["_ko"] - CALLER_LEAD), "season": s,
               "week": int(g["week"]), "game_id": g["game_id"], "team": t}
        for k, n in (("def_play_caller", "dpc"), ("off_play_caller", "opc"), ("head_coach", "hc")):
            v = row[h[k]].strip() if k in h and h[k] < len(row) else ""
            if v and v != "NA":
                rec[n] = v
        out.append(rec)
    return out


# ---------------------------------------------------------------------------------------------- into the store
def records(d: dict) -> dict:
    """{source: [records]} for one season's pass (known per decisions 4-5)."""
    s = d["season"]
    out = {k: [] for k in SOURCES if k != "callers"}
    for src, key, cls in (("scheme_pbp_def", "pbp_def", "game"), ("scheme_part_def", "part_def", "season_after"),
                          ("scheme_part_off", "part_off", "season_after"),
                          ("scheme_part_player", "part_player", "season_after"),
                          ("scheme_ftn_def", "ftn_def", "ftn"), ("scheme_ftn_off", "ftn_off", "ftn"),
                          ("scheme_ftn_player", "ftn_player", "ftn")):
        for r in d.get(key) or ():
            known = (s, SEASON_AFTER_WEEK) if cls == "season_after" else (s, r["week"])
            out[src].append(dict(r, season=s, known=known))
    for r in d.get("part_def") or ():
        o = {k: r[k] for k in ("game_id", "team", "opp", "week")}
        o.update({k: r[k] for k in ORACLE_FIELDS if k in r})
        out["scheme_oracle_def"].append(dict(o, season=s, known=(s, r["week"])))
    return out


def add_records(facts, recs: dict, callers: list | None = None):
    """Every source through fs_facts.add (the guarded add). `recs` {source: [records]} over all seasons."""
    for src, cls in SOURCES.items():
        if src == "callers":
            if callers is not None:
                FF.add(facts, "callers", "pregame", callers)
            continue
        FF.add(facts, src, cls, recs.get(src, []))
    return facts


def add(facts, seasons, cache_dir=None, fetch=False, log=None, timings=None, callers=True) -> dict:
    """Load every season's pass (from the cache, or one pass) and the play-caller list into `facts`. Returns
    {"absent": {source: [seasons]}}: what was not found (participation 2026, FTN before 2022, ...)."""
    seasons = sorted({int(x) for x in seasons})
    allrec = {k: [] for k in SOURCES}
    absent = {"pbp": [], "participation": [], "ftn": []}
    for s in seasons:
        t0 = time.time()
        d = season_facts(s, cache_dir, fetch, log)
        if timings is not None:
            timings[s] = time.time() - t0
        if d is None:
            absent["pbp"].append(s)
            continue
        if d.get("part_def") is None and s >= PART_FIRST:
            absent["participation"].append(s)
        if d.get("ftn_def") is None and s >= FTN_FIRST:
            absent["ftn"].append(s)
        for k, v in records(d).items():
            allrec[k] += v
        tag = hashlib.sha1(json.dumps(d["key"], sort_keys=True).encode()).hexdigest()[:10]
        facts.stamps[s] = f"{facts.stamps.get(s, '')}+scheme:{tag}"
    crec = None
    if callers:
        files = FF.Files(cache_dir, fetch, log, current=max(seasons))
        gh, gr = files.csv("games.csv", FF.GAMES_URL)
        ch, cr = files.csv("all_playcallers.csv", CALLERS_URL)
        crec = callers_rows(ch, cr, FF.Games(gh, gr)) if gh and ch else []
        if not crec:
            absent["callers"] = seasons
        crec = [r for r in crec if r["season"] <= max(seasons)]
        tag = hashlib.sha1(json.dumps(sorted((r["game_id"], r["team"], r.get("dpc"), r.get("opc"))
                                             for r in crec)).encode()).hexdigest()[:10]
        for s in seasons:
            facts.stamps[s] = f"{facts.stamps.get(s, '')}+callers:{tag}"
    add_records(facts, allrec, crec)
    return {"absent": absent}


# ---------------------------------------------------------------------------------------------- the estimate's quality
def _r2_corr(pairs):
    if len(pairs) < 3:
        return None, None, len(pairs)
    ys = [t for _, t in pairs]
    ps = [p for p, _ in pairs]
    my, mp = sum(ys) / len(ys), sum(ps) / len(ps)
    sst = sum((y - my) ** 2 for y in ys)
    sse = sum((y - p) ** 2 for p, y in pairs)
    cov = sum((p - mp) * (y - my) for p, y in pairs)
    vp = sum((p - mp) ** 2 for p in ps)
    return (1 - sse / sst if sst else None), (cov / math.sqrt(vp * sst) if vp and sst else None), len(pairs)


def quality(rows, cols, seasons, min_lab=40) -> dict:
    """Out-of-sample R^2 and correlation of d_<kind>_est and d_<kind>_prior against the oracle's season-to-date
    truth (d_oo_<kind>_s), on tw rows with min_lab labelled plays to date, per season and pooled."""
    out = {}
    for kind in ("man", "sh1"):
        for col in (f"d_{kind}_est", f"d_{kind}_prior", f"d_{kind}_best"):
            pooled = []
            for s in list(seasons) + ["pooled"]:
                pairs = []
                for i, r in enumerate(rows):
                    if s != "pooled" and r["season"] != s or s == "pooled" and r["season"] not in seasons:
                        continue
                    t, p, n = cols[f"d_oo_{kind}_s"][i], cols[col][i], cols["d_oo_man_n"][i]
                    if t is not None and p is not None and (n or 0) >= min_lab:
                        pairs.append((p, t))
                r2, c, n = _r2_corr(pairs)
                out[(col, s)] = {"r2": r2, "corr": c, "n": n}
    return out


def quality_run(seasons, log=print) -> dict:
    """Load the facts the scheme groups read, compute scheme_def and scheme_oracle on tw rows, report quality."""
    import shutil
    import tempfile
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import features_store as FS
    facts = FF.load(seasons, sources=["schedule", "pfr_def"], fetch=False)
    add(facts, range(PART_FIRST, max(seasons) + 1))
    d = tempfile.mkdtemp()
    try:
        shutil.copy(Path(__file__).resolve().parent / "fsg" / "scheme.py", d)
        reg = FS.fresh_registry(d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    feats = [f for f in reg.by(table="tw") if f.group in ("scheme_def", "scheme_oracle")]
    rows, cols = [], {}
    for s in seasons:
        rs = sorted(FS.default_universe(facts, s)["tw"], key=lambda r: (r["week"], r["team"]))
        c = FS.compute(facts, feats, rs, "tw")
        rows += rs
        for k, v in c.items():
            cols.setdefault(k, []).extend(v)
    q = quality(rows, cols, seasons)
    for (col, s), v in q.items():
        log(f"{col:14s} {s}: R2 {v['r2'] if v['r2'] is None else round(v['r2'], 3)}  corr "
            f"{v['corr'] if v['corr'] is None else round(v['corr'], 3)}  n {v['n']}")
    return q


def main(argv=None):
    import argparse
    import resource
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["check", "quality"])
    ap.add_argument("seasons", nargs="+", type=int)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "quality":
        quality_run(a.seasons)
        return
    for s in a.seasons:
        t0 = time.time()
        d = season_facts(s, fetch=a.fetch, log=print, use_cache=not a.no_cache)
        if d is None:
            print(f"{s}: no play-by-play")
            continue
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        n = {k: (len(v) if v is not None else None) for k, v in d.items() if k not in ("key", "season")}
        lab = sum(r.get("lab", 0) for r in d.get("part_def") or ())
        man = sum(r.get("man", 0) for r in d.get("part_def") or ())
        print(f"{s}: {time.time() - t0:.1f} s, peak {rss:.0f} MB; {n}; labelled {lab}, man share "
              f"{man / lab if lab else float('nan'):.3f}")


if __name__ == "__main__":
    main()
