"""fs_facts_game.py: team and game facts the feature store's job 6 needs beyond fs_facts.py and fs_facts_pbp.py
(design: reports/foundation_design.md 1.1 S5, S21, 1.3, 3.5; job 6 of section 7).

Four sources added through `fs_facts.add` (the guarded add): three of class `game` (known from the week after the
game, `known=(season, week)`) and the season's fixture list (class `static`):

    def_game    one record per offence-defence game: what each defense allowed, as `def_rates.aggregate` counts it
                (`team` = the defense, `off` = the offence, `dr_<field>` = each of def_rates.GF but `games`)
    proe_team   one record per team-game: neutral-situation pass rate over expected as `features.pbp_aggregates`
                counts it (`proe_sum` over `proe_n` plays; early downs, win probability 20-80%, not the last 2 min)
    qbr         one record per quarterback-game: ESPN's QBR (`qbr_total`, `qbr_raw`, `qb_plays`, `pts_added`,
                `epa_total` and its parts `epa_pass`, `epa_run`, `epa_sack`, `epa_pen`, `exp_sack`), with `team`
                and `opp` in the store's codes
    fixtures    static: one record per REG game of the season (`game_id`, `week`, `home`, `away`; no lines, times or
                results), known from the schedule's release (`known=(season, 1)`, utc 15 May of the season): what
                the playoff-odds simulation needs of the games still to play (team.py's t_state_po_prob)

    add(facts, seasons, cache_dir=None, fetch=False, log=None, sources=SOURCES) -> {source: [seasons absent]}
    def_records(agg, season, games) / proe_records(agg, season, games) / qbr_records(head, rows, seasons, games)
    fixture_records(games, seasons)
    python scripts/fs_facts_game.py check 2025     counts and times (reads .cache; never writes it)

Decisions (the simplest reading where the design left a choice):
 1. History from fs_facts.FIRST (2019) through max(seasons), regular season only; a record without a REG game of
    its team and week in games.csv is dropped. A def_game side whose code is not the game's (2019 play-by-play
    writes LV for OAK) takes the game's code for that side.
 2. def_game reads `.cache/defrates_pbp_{s}.json` (def_rates' own cache) when it covers the season: a finished
    season always; the current season (the latest in the facts' player_stats) when its latest week reaches the
    stats' latest week. Otherwise (2019 has no cache; the current season's cache lags) the aggregate is computed in
    memory with `def_rates.aggregate` from the season's play-by-play file (fs_facts_pbp.source_path), positions
    from the facts' player_stats, and never written: this module adds no file to the cache.
 3. proe_team reads `.cache/pbp_agg_{s}.json` (2020 on; features.py writes it). No 2019 file exists and this
    module does not fetch play-by-play to make one: 2019 is absent (a 2020 row's last-season PROE window is null).
 4. qbr reads `qbr_week_level.csv` (nflverse espn_data release) from the cache, fetched into it with `fetch`
    (fs_facts.Files, as the other loaders). ESPN's `rank` column and ids, names and headshots are dropped. Team
    codes go through fs_facts.team (WSH -> WAS, LAR -> LA, ...). ESPN's `team_abb` is the passer's latest team,
    not his team in that game (a QB traded in Week 6 has his earlier games under his new team), so the game is
    found through `opp_abb` and the record's team is the other side of that game; a row whose opponent has no REG
    game that week is dropped. As fs_facts decision 12, it is a live file: fetched again when over a day old.
 5. Stamps: each season's stamp gains a short hash of what was read for it, so store parts rebuild when it changes.
 6. fixtures are games.csv's REG games as the file stands (a game moved to another week, as in 2020, sits in its
    final week; a cancelled one, 2022 BUF-CIN, is listed with no result). The pairings are published in May.
 7. `fs_facts_pbp.add` must be given the history seasons too, not only the built ones: called with `[2025]` alone,
    the 2024 `pbp_team` records are missing and team.py's ten `d_tmix_*_ps` columns are null for every 2025 row.
Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import def_rates as DR  # noqa: E402
import fs_facts as FF  # noqa: E402
import fs_facts_pbp as FP  # noqa: E402

SOURCES = ("def_game", "proe_team", "qbr", "fixtures")
FIXTURE_UTC = "{}-05-15T00:00:00Z"
QBR_URL = "https://github.com/nflverse/nflverse-data/releases/download/espn_data/qbr_week_level.csv"
QBR_FILE = "qbr_week_level.csv"
DR_FIELDS = tuple(f for f in DR.GF if f != "games")
QBR_KEEP = {"qbr_total": "qbr_total", "qbr_raw": "qbr_raw", "qb_plays": "qb_plays", "pts_added": "pts_added",
            "epa_total": "epa_total", "pass": "epa_pass", "run": "epa_run", "sack": "epa_sack",
            "penalty": "epa_pen", "exp_sack": "exp_sack"}

VERSION = "fs_facts_game-1"   # the code version: fs_build folds it into the facts' loader_version


def _team(t):
    return FF.team(str(t)) if t not in (None, "") else None


def def_records(agg: dict, season: int, games: FF.Games) -> list:
    """def_game records from a def_rates aggregate ({"g": {"wk|off|def": GF vector}})."""
    out = []
    for key, v in agg.get("g", {}).items():
        wk, off, de = key.split("|")
        w, off, de = int(wk), _team(off), _team(de)
        g = games.game(season, w, de) or games.game(season, w, off)
        if g is None:
            continue
        sides = {FF.team(g["home_team"]), FF.team(g["away_team"])}
        if de not in sides or off not in sides:   # a relocated team's code (2019 play-by-play says LV for OAK)
            if de in sides:
                off = (sides - {de}).pop()
            elif off in sides:
                de = (sides - {off}).pop()
            else:
                continue
        r = {"known": (season, w), "season": season, "week": w, "game_id": g["game_id"], "team": de, "off": off}
        for f, x in zip(DR.GF, v):
            if f != "games":
                r["dr_" + f] = x
        out.append(r)
    return out


def proe_records(agg: dict, season: int, games: FF.Games) -> list:
    """proe_team records from a pbp_aggregates cache ({"proe": {"TEAM|wk": [sum, n]}})."""
    out = []
    for key, (tot, n) in agg.get("proe", {}).items():
        t, wk = key.split("|")
        t, w = _team(t), int(wk)
        g = games.game(season, w, t)
        if g is None or not n:
            continue
        out.append({"known": (season, w), "season": season, "week": w, "game_id": g["game_id"], "team": t,
                    "proe_sum": float(tot), "proe_n": int(n)})
    return out


def qbr_records(head, rows, seasons, games: FF.Games) -> list:
    hix = {h: i for i, h in enumerate(head or [])}
    need = ("season", "season_type", "team_abb", "opp_abb", "game_week")
    if not head or any(k not in hix for k in need):
        return []
    out = []
    for row in rows:
        g = lambda k: row[hix[k]] if hix.get(k) is not None and hix[k] < len(row) else ""  # noqa: E731
        if g("season_type") != "Regular":
            continue
        s, w = FF.val(g("season")), FF.val(g("game_week"))
        if s not in seasons or not isinstance(w, int):
            continue
        o = _team(g("opp_abb"))
        gm = games.game(s, w, o) if o else None
        if gm is None:
            continue
        sides = (FF.team(gm["home_team"]), FF.team(gm["away_team"]))
        t = sides[1] if sides[0] == o else sides[0]   # decision 4: the passer's team is the opponent's opponent
        r = {"known": (s, w), "season": s, "week": w, "game_id": gm["game_id"], "team": t, "opp": o}
        for k, n in QBR_KEEP.items():
            x = FF.val(g(k)) if k in hix else None
            if isinstance(x, (int, float)):
                r[n] = x
        if "qb_plays" in r:
            out.append(r)
    return out


def fixture_records(games: FF.Games, seasons) -> list:
    """fixtures records (decision 6): every REG game of `seasons`, known from the schedule's release."""
    out = []
    for g in games.raw:
        s = int(g["season"])
        if s in seasons:
            out.append({"known": (s, 1), "utc": FIXTURE_UTC.format(s), "season": s, "week": int(g["week"]),
                        "game_id": g["game_id"], "home": FF.team(g["home_team"]), "away": FF.team(g["away_team"])})
    return out


def _positions(facts, season) -> dict:
    """{gsis: position} from the season's player_stats lines (def_rates' `positions`)."""
    out = {}
    for r in facts.rows("player_stats"):
        if r.get("season") == season and r.get("pid") and isinstance(r.get("position"), str):
            out[r["pid"]] = r["position"]
    return out


def _stamp(facts, s, tag, obj):
    h = hashlib.sha1(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:10]
    facts.stamps[s] = f"{facts.stamps.get(s, '')}+{tag}:{h}"


def _def_agg(facts, s, d: Path, cur, log):
    """(aggregate, how) for one season, decision 2; (None, why) when neither the cache nor a file has it."""
    cache = d / f"defrates_pbp_{s}.json"
    agg = None
    if cache.exists():
        try:
            agg = json.loads(cache.read_text())
        except ValueError:
            agg = None
    need = cur[1] if cur and cur[0] == s else None
    have = max((int(k.split("|")[0]) for k in (agg or {}).get("g", {})), default=0)
    if agg is not None and (need is None or have >= need):
        return agg, f"cache to Week {have}"
    src = FP.source_path(s, d, fetch=False)
    if src is None:
        return agg, f"cache to Week {have}; no play-by-play file" if agg else "absent"
    import gzip
    opener = gzip.open if str(src).endswith(".gz") else open
    with opener(src, "rt", newline="") as fh:
        agg = DR.aggregate(fh, _positions(facts, s))
    have = max((int(k.split("|")[0]) for k in agg.get("g", {})), default=0)
    if log and need and have < need:
        log(f"def_game {s}: play-by-play to Week {have}, stats to {need}")
    return agg, f"computed from {src.name} to Week {have}"


def add(facts, seasons, cache_dir=None, fetch=False, log=None, sources=SOURCES, timings=None) -> dict:
    """Add the sources for history 2019 .. max(seasons). Returns {source: [seasons with no data]}."""
    d = Path(cache_dir or FF.CACHE)
    files = FF.Files(d, fetch=fetch, log=log, current=max(int(x) for x in seasons))
    head, rows = files.csv("games.csv", FF.GAMES_URL)
    games = FF.Games(head, rows)
    span = list(range(min(FF.FIRST, min(seasons)), max(seasons) + 1))
    cur = FP.latest_played(facts)
    absent = {s: [] for s in sources}
    if "def_game" in sources:
        recs = []
        for s in span:
            t0 = time.time()
            agg, how = _def_agg(facts, s, d, cur, log)
            if timings is not None:
                timings[f"def_game_{s}"] = round(time.time() - t0, 2)
            if not agg:
                absent["def_game"].append(s)
                continue
            if log:
                log(f"def_game {s}: {how}")
            recs += def_records(agg, s, games)
            # the stamp is what the facts hold (latest week, games), never `how`: cache and recompute differ there
            have = max((int(k.split("|")[0]) for k in agg.get("g", {})), default=0)
            _stamp(facts, s, "dr", [have, len(agg.get("g", {}))])
        FF.add(facts, "def_game", "game", recs)
    if "proe_team" in sources:
        recs = []
        for s in span:
            p = d / f"pbp_agg_{s}.json"
            if not p.exists():
                absent["proe_team"].append(s)
                continue
            agg = json.loads(p.read_text())
            recs += proe_records(agg, s, games)
            _stamp(facts, s, "proe", [p.stat().st_size, int(p.stat().st_mtime)])
        FF.add(facts, "proe_team", "game", recs)
    if "qbr" in sources:
        qh, qrows = files.csv(QBR_FILE, QBR_URL if fetch else None)
        recs = qbr_records(qh, qrows, set(span), games)
        have = {r["season"] for r in recs}
        absent["qbr"] = [s for s in span if s not in have]
        for s in have:
            _stamp(facts, s, "qbr", sorted((r["game_id"], r["team"], r.get("qbr_total"))
                                           for r in recs if r["season"] == s))
        FF.add(facts, "qbr", "game", recs)
    if "fixtures" in sources:
        recs = fixture_records(games, set(span))
        have = {r["season"] for r in recs}
        absent["fixtures"] = [s for s in span if s not in have]
        for s in have:
            _stamp(facts, s, "fx", sorted((r["game_id"], r["week"]) for r in recs if r["season"] == s))
        FF.add(facts, "fixtures", "static", recs)
    return absent


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("season", type=int)
    a = ap.parse_args(argv)
    t0 = time.time()
    f = FF.load([a.season], sources=["schedule", "player_stats"], fetch=False)
    t1 = time.time()
    tm = {}
    absent = add(f, [a.season], log=print, timings=tm)
    print(f"facts {t1 - t0:.1f}s, job 6 sources {time.time() - t1:.1f}s; absent {absent}; {tm}")
    for s in SOURCES:
        rs = f.rows(s)
        by = {}
        for r in rs:
            by[r["season"]] = by.get(r["season"], 0) + 1
        print(s, len(rs), by)


if __name__ == "__main__":
    main()
