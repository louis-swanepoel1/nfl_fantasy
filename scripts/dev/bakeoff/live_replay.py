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
    ids = ("season", "week", "pid", "team", "opp", "game_id", "pos", "kickoff_utc", "neutral_game")   # + the neutral flag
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


def wednesday_now(facts, season, week):
    """Wednesday 16:10 UTC before the week's first Sunday kickoff (the regular build after the waiver run)."""
    sun = sunday_now(facts, season, week, before_min=0)
    d = (sun - dt.timedelta(days=4)).date()
    return dt.datetime(d.year, d.month, d.day, 16, 10, tzinfo=UTC)


def no_report(facts, season, week):
    """The facts without the week's injury report (midweek: no report has ruled, nothing listed yet)."""
    import fs_live as L
    out = L.overlay(facts)
    src = facts._src.get("injuries")
    if src:
        out.add("injuries", src["cls"], [r for r in facts.rows("injuries") if r["known"] != (season, week)],
                src["index"])
    return out


def synthetic_statuses(U, season, week, share=2):
    """Sleeper-shaped statuses for a sample of the players the week's nflverse report later listed with a game
    status (every `share`-th by a hash of the id): {sleeper id: {injury_status, injury_body_part}}. A replay
    device: it exercises the status-merged path with the statuses Sleeper would show once news breaks."""
    import hashlib
    out = {}
    for r in U.raw[season]["injuries"]:
        if int(r["week"]) != week or (r.get("report_status") or "") not in ("Out", "Doubtful", "Questionable"):
            continue
        g = r.get("gsis_id")
        sid = U.to_sleeper.get(g)
        if not sid or int(hashlib.md5(g.encode()).hexdigest(), 16) % share:
            continue
        out[sid] = {"injury_status": r["report_status"], "injury_body_part": r.get("report_primary_injury") or None}
    return out


def champion_rows_midweek(U, season, week, statuses=None):
    """The champion's rows as a midweek build makes them: the week's nflverse report lines hidden (and, with
    statuses, the status-merged live path; Sleeper's projection file is read from the cache, never fetched)."""
    import fs_live as L
    import matrix as MX
    keep_inj, keep_proj = U.raw[season]["injuries"], MX.F.sleeper_week_proj
    U.raw[season]["injuries"] = [r for r in keep_inj if int(r["week"]) != week]
    MX.F.sleeper_week_proj = lambda f, s, w, live=False: keep_proj(f, s, w, live=False)
    try:
        return L.champion_rows(U, season, week, statuses)
    finally:
        U.raw[season]["injuries"] = keep_inj
        MX.F.sleeper_week_proj = keep_proj


def build_midweek(season, weeks, log=print):
    """2026 midweek replay: rows at Wednesday 16:10 UTC with no report (mid_<s>_<w>) and the same with synthetic
    Sleeper statuses through fs_live.fast_rows (midst_<s>_<w>)."""
    import fs_build
    import fs_live as L
    reg = L.registry()
    facts = fs_build.load([season], fetch=False)
    U = L.cache_universe()
    cols = {p: keep_cols(p) for p in POS}
    for w in weeks:
        f1, f2 = LIVE / f"mid_{season}_{w}.json.gz", LIVE / f"midst_{season}_{w}.json.gz"
        if f1.exists() and f2.exists():
            continue
        now = wednesday_now(facts, season, w)
        mf = no_report(facts.truncated(season, w), season, w)
        t = time.time()
        ch = champion_rows_midweek(U, season, w)
        t_ch = time.time() - t
        t = time.time()
        live = L.live_rows(U, season, w, None, facts=mf, reg=reg, now=now, champ_rows=ch)
        t_live = time.time() - t
        st = synthetic_statuses(U, season, w)
        ch2 = champion_rows_midweek(U, season, w, st)
        t = time.time()
        fast = L.fast_rows(live, U, season, w, statuses=st, facts=mf, reg=reg, champ_rows=ch2, now=now)
        t_fast = time.time() - t
        for res, f, extra in ((live, f1, {"champ_s": round(t_ch, 1), "live_rows_s": round(t_live, 1)}),
                              (fast, f2, {"statuses": len(st), "fast_rows_s": round(t_fast, 1)})):
            rows = {p: slim(L.join(res, p, reg), cols[p], p) for p in POS}
            fin = res["tables"]["pw"]["cols"].get("a_report_final") or []
            on = res["tables"]["pw"]["cols"].get("a_rep_on") or []
            info = dict(extra, now=now.isoformat(), rows={p: len(v) for p, v in rows.items()},
                        report_final_1=sum(1 for v in fin if v == 1), report_final_0=sum(1 for v in fin if v == 0),
                        rep_on_nonnull=sum(1 for v in on if v not in (None, 0)), notes=res["notes"],
                        peak_gb=round(peak_gb(), 2))
            f.write_bytes(gzip.compress(json.dumps({"meta": info, "rows": rows}).encode()))
            log(w, f.name, json.dumps(info), flush=True)


LATER = ROOT / ".cache" / "champcheck" / "later"
NEXT_KNOWN = ("schedule", "callers", "bio")     # week w + 1 records a build at week w already has


def next_facts(facts, season, week):
    """The facts a build at week w reads for week w + 1's rows: Facts.truncated(season, week) plus week w + 1's
    schedule (games, kickoffs, lines: posted a week ahead), play callers and bios. Without them week w + 1's
    team, opponent and game columns are all empty (section 6's first next-week rows were)."""
    import fs_live as L
    trunc = facts.truncated(season, week)
    out = L.overlay(trunc)
    nxt = (season, week + 1)
    for name in NEXT_KNOWN:
        src = facts._src.get(name)
        if src:
            out.add(name, src["cls"], trunc.rows(name) + [r for r in facts.rows(name) if r["known"] == nxt],
                    src["index"])
    return out


def legacy_names(pos):
    """The champion's legacy column names at the position (from a Phase 4 export; stdlib)."""
    f = ROOT / ".cache" / "champcheck" / "export" / f"{pos}_2026_8.json.gz"
    return json.loads(gzip.decompress(f.read_bytes()))["hist"]["legacy"]


def build_later(seasons, w0=2, w1=16, log=print):
    """Rolling-origin later weeks, the feature side: for every build week w of each season, week w + 1's rows as
    fs_live.next_week_rows makes them from next_facts (truncated at w + week w + 1's schedule; `now` = the
    Sunday-morning build), with the
    league values neutral() needs. One file a (season, week) under .cache/champcheck/later/; restartable.
    The legacy columns in these rows are the champion's week w + 1 rows from the full cache (week w's game
    included); review.py later replaces them with week w's own legacy and week w + 1's game (point-in-time)."""
    import fs_build
    import fs_live as L
    LATER.mkdir(parents=True, exist_ok=True)
    reg = L.registry()
    U = L.cache_universe()
    cols = {p: sorted(set(keep_cols(p)) | set(legacy_names(p))) for p in POS}
    for season in seasons:
        todo = [w for w in range(w0, w1 + 1) if not (LATER / f"next_{season}_{w}.json.gz").exists()]
        if not todo:
            continue
        t = time.time()
        facts = fs_build.load([season], fetch=False)
        log(season, "facts", round(time.time() - t, 1), "s", flush=True)
        for week in todo:
            t = time.time()
            now = sunday_now(facts, season, week)
            trunc = next_facts(facts, season, week)
            nx = L.next_week_rows(U, season, week, facts=trunc, reg=reg, now=now)
            lg = L.league_values(nx)
            rows = {p: slim(L.join(nx, p, reg), cols[p], p) for p in POS}
            info = {"season": season, "build_week": week, "now": now.isoformat(), "s": round(time.time() - t, 1),
                    "rows": {p: len(v) for p, v in rows.items()}, "peak_gb": round(peak_gb(), 2)}
            (LATER / f"next_{season}_{week}.json.gz").write_bytes(
                gzip.compress(json.dumps({"meta": info, "rows": rows, "league": lg}).encode()))
            log(json.dumps(info), flush=True)
            del nx, trunc
        del facts


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "later":
        build_later([int(s) for s in sys.argv[2].split(",")])
        raise SystemExit(0)
    if cmd == "midweek":
        build_midweek(int(sys.argv[2]), list(range(int(sys.argv[3]), int(sys.argv[4]) + 1)))
        raise SystemExit(0)
    season = int(sys.argv[2])
    if cmd == "rows":
        a, b = int(sys.argv[3]), int(sys.argv[4] if len(sys.argv) > 4 else sys.argv[3])
        build_rows(season, list(range(a, b + 1)))
    elif cmd == "next":
        a, b = int(sys.argv[3]), int(sys.argv[4] if len(sys.argv) > 4 else sys.argv[3])
        build_next(season, list(range(a, b + 1)))
    else:
        raise SystemExit(__doc__)
