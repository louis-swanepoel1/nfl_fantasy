"""Phase 4 live replay, the feature side (standard library; run it with numpy hidden): the week's rows as a live
build makes them, through fs_live, with only what was known before the decisive Sunday build.

    python3 scripts/dev/bakeoff/live_replay.py rows 2026 8 11     # .cache/champcheck/live/rows_<season>_<week>.json.gz
    python3 scripts/dev/bakeoff/live_replay.py next 2026 8 10      # week + 1 and neutral rows from each week's build

For each week: facts = fs_build.load (cache only) truncated at the week (Facts.truncated: later weeks and the week's
post-game records are gone; the week's pre-game records stay, as the parity check T7 reads them); `now` = the week's
first Sunday kickoff - 60 min (the Sunday-morning team-news build), which bounds finality and depth snapshots
inside fs_live. STRICT=1 also drops the week's pre-game records dated at or after `now` (Facts.truncated with
kickoff = now): that hides the schedule rows of every game after `now` (dated at kickoff), which a live build has,
so it is a diagnostic, not the replay; fs_live.live_rows with no Sleeper statuses (Sleeper
keeps no status history), so the nflverse report counts where its team's final report had ruled by `now`, else
reads "not yet" (finality as live). Lines are what the cached schedule holds (closing lines: the live path reads
the schedule of the moment; the cache cannot give an earlier one). Rows are fs_live.join's, per position, kept to
the columns the exported models read (every store column at the position, plus the legacy inputs).
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
sys.path.insert(0, str(SCRIPTS))
ROOT = SCRIPTS.parent
LIVE = ROOT / ".cache" / "champcheck" / "live"
POS = ("RB", "WR", "TE")
UTC = dt.timezone.utc


def peak_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024


def sunday_now(facts, season, week, before_min=60):
    import fs_live as L
    kick = L._kickoffs(facts, season, week)
    sun = sorted({ko for ko, _ in kick.values() if ko.weekday() == 6})
    first = sun[0] if sun else min(ko for ko, _ in kick.values())
    return first - dt.timedelta(minutes=before_min)


def truncate(facts, season, week, now):
    import os
    if os.environ.get("STRICT") == "1":
        return facts.truncated(season, week, kickoff=now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return facts.truncated(season, week)


def keep_cols(pos):
    """The columns the exports read: the store's usable columns at the position (the bake-off's F1) + legacy."""
    import features_store as FS
    sys.path.insert(0, str(SCRIPTS / "dev"))
    import fs_store_report as R
    man = FS.load_manifest()
    return list(R.usable_cols(man, pos))


def slim(rows, cols, pos):
    ids = ("season", "week", "pid", "team", "opp", "game_id", "pos", "kickoff_utc")
    return [{**{k: r.get(k) for k in ids}, **{c: r.get(c) for c in cols}} for r in rows if r.get("pos") == pos]


def build_rows(season, weeks, log=print):
    import fs_build
    import fs_live as L
    LIVE.mkdir(parents=True, exist_ok=True)
    reg = L.registry()
    t0 = time.time()
    facts = fs_build.load([season], fetch=False)
    t_facts = time.time() - t0
    t = time.time()
    U = L.cache_universe()
    t_u = time.time() - t
    cols = {p: keep_cols(p) for p in POS}
    meta = {"facts_s": round(t_facts, 1), "universe_s": round(t_u, 1), "weeks": {}}
    for w in weeks:
        out = LIVE / f"rows_{season}_{w}.json.gz"
        if out.exists():
            continue
        now = sunday_now(facts, season, w)
        t = time.time()
        trunc = truncate(facts, season, w, now)
        t_tr = time.time() - t
        t = time.time()
        live = L.live_rows(U, season, w, None, facts=trunc, reg=reg, now=now)
        t_live = time.time() - t
        t = time.time()
        rows = {p: slim(L.join(live, p, reg), cols[p], p) for p in POS}
        t_join = time.time() - t
        final = live["tables"]["pw"]["cols"].get("a_report_final") or []
        info = {"now": now.isoformat(), "truncate_s": round(t_tr, 1), "live_rows_s": round(t_live, 1),
                "join_s": round(t_join, 1), "timings": {k: round(v, 2) for k, v in live["timings"].items()},
                "rows": {p: len(v) for p, v in rows.items()}, "report_final_share":
                round(sum(1 for v in final if v == 1) / max(1, sum(1 for v in final if v is not None)), 3),
                "peak_gb": round(peak_gb(), 2), "notes": live["notes"]}
        out.write_bytes(gzip.compress(json.dumps({"meta": info, "rows": rows}).encode()))
        meta["weeks"][w] = info
        log(w, json.dumps(info), flush=True)
    (LIVE / f"rows_meta_{season}.json").write_text(json.dumps(meta, indent=1))
    return meta


def build_next(season, weeks, log=print):
    """For each build week w: week w + 1's rows (no statuses) and each row on a neutral game, as the live page
    needs them (Future lineups: next week; later weeks: (next week + neutral) / 2)."""
    import fs_build
    import fs_live as L
    reg = L.registry()
    facts = fs_build.load([season], fetch=False)
    U = L.cache_universe()
    cols = {p: keep_cols(p) for p in POS}
    out = {}
    for week in weeks:
        f = LIVE / f"next_{season}_{week}.json.gz"
        if f.exists():
            continue
        now = sunday_now(facts, season, week)
        trunc = truncate(facts, season, week, now)
        t = time.time()
        nx = L.next_week_rows(U, season, week, facts=trunc, reg=reg, now=now)
        t_next = time.time() - t
        lg = L.league_values(nx)
        rows, neut = {}, {}
        t = time.time()
        for p in POS:
            j = L.join(nx, p, reg)
            rows[p] = slim(j, cols[p], p)
            neut[p] = slim([L.neutral(r, lg, reg) for r in j], cols[p], p)
        t_neu = time.time() - t
        info = {"build_week": week, "now": now.isoformat(), "next_s": round(t_next, 1), "join_neutral_s": round(t_neu, 1),
                "rows": {p: len(v) for p, v in rows.items()}, "peak_gb": round(peak_gb(), 2)}
        f.write_bytes(gzip.compress(json.dumps({"meta": info, "rows": rows, "neutral": neut}).encode()))
        out[week] = info
        log(json.dumps(info), flush=True)
    return out


if __name__ == "__main__":
    cmd, season = sys.argv[1], int(sys.argv[2])
    if cmd == "rows":
        a, b = int(sys.argv[3]), int(sys.argv[4] if len(sys.argv) > 4 else sys.argv[3])
        build_rows(season, list(range(a, b + 1)))
    elif cmd == "next":
        a, b = int(sys.argv[3]), int(sys.argv[4] if len(sys.argv) > 4 else sys.argv[3])
        build_next(season, list(range(a, b + 1)))
    else:
        raise SystemExit(__doc__)
