#!/usr/bin/env python3
"""fs_live.py: the coming week's feature rows through the store's own registry (design: reports/foundation_design.md
3.8, 3.9, 5.3 and T7 in 3.6; Phase 2 job 9). Nothing here is wired into the board (Phase 5 does that).

    live_facts(facts, season, week, statuses=None, id_map=None, now=None, teams=None) -> Facts
    champion_rows(U, season, week, statuses=None, champ=None) -> [rows]     matrix.week_rows + the champion's fields
    live_rows(U, season, week, statuses=None, facts=None, ...) -> result      every group, one week
    fast_rows(prev, U, season, week, statuses=None, facts=None, ...) -> result  status_dependent features only
    next_week_rows(U, season, week, ...) -> result                           live_rows for week + 1 (no statuses)
    join(result, pos=None) -> [row dicts]          pw + t_* (team) + o_* (opponent's d_*) + g_* + x_* formulas
    league_values(result) -> {col: value}; neutral(row, league=None) -> row  the row on a neutral game
    registry_hash(reg) / check_export(export, reg) the export-side check of feature names and the registry hash
    stored_week(season, week, root) / history_week(facts, season, week, ...) / compare(a, b)   T7
    python3 scripts/fs_live.py parity 2025 10 [--root DIR]   T7 on a finished week (reads .cache only)
    python3 scripts/fs_live.py time 2026 14                  timings of the full and the fast path

A result is {"season", "week", "registry_hash", "tables": {table: {"rows": [id rows], "cols": {name: [values]}}},
"timings": {...}, "notes": [...]}: the store's own layout (one column list a feature, the rows in key order).

Decisions (the simplest reading where the design left a choice):
 1. Same registry, same facts. The facts are `fs_build.load`'s (the caller passes them; the live build loads them
    once). Only live adds: this week's injury records re-read for finality (2) and Sleeper's statuses (3). The
    latest depth snapshot and the current lines are what the cached files hold (fs_facts already serves the
    latest snapshot under an unplayed week and games.csv's lines of the moment), so nothing more is added.
 2. Finality: a team's records of the week carry `final` = 1 once its final report has ruled, by the one rule
    `returns.report_pending` (a game status for a player of the team or of a team playing the same date, or the day
    before the game), else 0 (a mid-week file: avail.py then reads "not yet"). History records are all final, so a
    finished week gets 1 wherever the history does, given `now` at or after the week's last kickoff.
 3. Sleeper's statuses ({Sleeper id: {"injury_status", "injury_body_part"}}, actuals.live_statuses) are merged by
    the existing rule (`matrix.merge_live_report`: the more serious counts). A status that changes his reading
    becomes a report record of the week (practice kept, `final` the team's flag), dated `now` (and before the
    kickoff). A team whose game has kicked off gets none (as `matrix.live_pregame`: the pre-game report stands).
 4. The pw universe is the champion's live rows (`champion_rows`: matrix.week_rows with the statuses, the
    champion's fields rebuilt, keyed by champ.py's rule), attached as the `champ` source for the legacy group;
    Week 1 uses champ.py's Week 1 rule. tw and gm rows are the schedule's (`features_store.default_universe`).
    A caller may pass `pw_rows` (tests, a replay) and `champ_rows` (rows it already made).
 5. The facts are an overlay: a copy that shares every source but the replaced ones (`injuries`, `champ`), with its
    own empty memo; the loaded facts are never changed.
 6. Fast path: features marked status_dependent are recomputed; every other column is copied from the previous
    result (same season and week) by key; a row the previous result lacks is computed in full. The legacy group
    reads the champion's rows, which depend on statuses too: it is refreshed when the caller passes fresh
    `champ_rows` (the board makes them in a team-news build anyway), else copied and named in `notes`.
 7. Week + 1: the same call; this week's games are simply not in the facts yet (`a_unplayed_before` says so). No
    statuses are applied (Sleeper's are this week's) and no team has a final report yet.
 8. Neutral game (design 5.3, later weeks): the columns about this week's game take their league value. g_* and
    o_* (the opponent's d_*): the league mean (`league_values`: over the result's gm rows, and over its tw rows'
    d_* for o_*), except deviations from the league (`_d`) 0 and ids null; t_g_*: home and win chance 0.5,
    spread, li, rest difference and the 7-point flags 0, implied points half the league's mean total, the rest the
    league mean; the row's `home` 0.5 and `opp`/`game_id` null. Legacy columns follow the champion's own neutral
    game (`later_weeks.neutral_row`: lines and opponent neutral, implied-scaled inputs rescaled to 22; weather and
    rest kept), plus `om_k_imp2` rescaled by (22 / implied)^2 and `def_nq_late` 0. x_* are recomputed.
 9. Export check: the registry hash is a hash of every group's hash and every x_* formula. A feature an export
    names that the registry lacks takes the export's fill (or null) and adds a warning; a hash mismatch is a
    warning, never an error (design 3.9).
Standard library only."""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import features_store as FS  # noqa: E402

UTC = _dt.timezone.utc
STATUS_LEAD = _dt.timedelta(minutes=1)    # a merged status is dated at least this long before kickoff
LIVE_SOURCES = ("injuries", "champ")


# ---------------------------------------------------------------------------------------------- registry
def registry(reg=None):
    if reg is not None:
        return reg
    FS.discover()
    return FS.REGISTRY


def registry_hash(reg=None) -> str:
    reg = registry(reg)
    h = hashlib.sha256(f"v{FS.STORE_VERSION}".encode())
    for g in reg.groups():
        h.update(f"{g}={reg.group_hash(g)};".encode())
    for n in sorted(reg.inter):
        h.update(f"{n}={reg.inter[n]['formula']};".encode())
    return h.hexdigest()[:16]


def check_export(export: dict, reg=None) -> dict:
    """Decision 9. export: {"features": [names], "registry_hash": str, "fill": {name: value}}. Returns {"ok",
    "missing", "fill" (for the missing ones), "warnings"}."""
    reg = registry(reg)
    have = {n for f in reg.features for n in f.names} | set(reg.inter)
    have |= {"o_" + n[2:] for f in reg.by(table="tw") for n in f.names if n.startswith("d_")}
    unusable = {n for f in reg.features if not f.usable for n in f.names}
    names = list(export.get("features") or [])
    missing = [n for n in names if n.split("__na")[0] not in have]
    warnings = []
    fill = {}
    for n in missing:
        fill[n] = (export.get("fill") or {}).get(n)
        warnings.append(f"model input {n} is not in the feature store; it takes the export's fill ({fill[n]})")
    bad = [n for n in names if n in unusable or ("d_" + n[2:]) in unusable and n.startswith("o_")]
    for n in bad:
        warnings.append(f"model input {n} is marked unusable in the registry")
    want, got = export.get("registry_hash"), registry_hash(reg)
    if want and want != got:
        warnings.append(f"the model was trained on registry {want}; the store is now {got}")
    return {"ok": not warnings, "missing": missing, "fill": fill, "warnings": warnings}


# ---------------------------------------------------------------------------------------------- facts
def _utc(t) -> _dt.datetime:
    if isinstance(t, _dt.datetime):
        return t.astimezone(UTC) if t.tzinfo else t.replace(tzinfo=UTC)
    return _dt.datetime.strptime(FS.canon_utc(t), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def _iso(t: _dt.datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def overlay(facts: FS.Facts) -> FS.Facts:
    """Decision 5: a copy sharing every source (records and indexes), with its own memo. `add` on it replaces a
    source in the copy only."""
    out = FS.Facts(facts.stamps, facts.loader_version)
    out._src = dict(facts._src)
    for k in ("fs_missing", "fs_absent"):
        if hasattr(facts, k):
            setattr(out, k, getattr(facts, k))
    return out


def _kickoffs(facts, season, week) -> dict:
    out = {}
    for g in facts.rows("schedule"):
        if g.get("season") == season and g.get("week") == week and g.get("kickoff_utc"):
            ko = _utc(g["kickoff_utc"])
            out[g["home"]] = (ko, g["game_id"])
            out[g["away"]] = (ko, g["game_id"])
    return out


def final_teams(recs, kick: dict, week: int, now) -> dict:
    """{team: 1 | 0}: has the team's final report ruled (decision 2, returns.report_pending)?"""
    import returns as RT
    rep = RT.Reports([{"week": week, "team": r.get("team"), "report_status": r.get("status") or "",
                       "gsis_id": r.get("pid"), "full_name": r.get("full_name") or "",
                       "report_primary_injury": r.get("injury") or ""} for r in recs])
    kos = {t: ko for t, (ko, _) in kick.items()}
    return {t: int(not RT.report_pending(rep, t, week, now, ko, kos)) for t, ko in kos.items()}


def live_facts(facts, season, week, statuses=None, id_map=None, now=None, teams=None) -> FS.Facts:
    """The facts as a live build at `now` reads them for (season, week): decisions 1-3 and 5. teams: {pid: team}
    for players Sleeper lists whom the week's report does not (the pw universe's rows)."""
    out = overlay(facts)
    cut = (int(season), int(week))
    now = _utc(now) if now is not None else None
    kick = _kickoffs(facts, *cut)
    rows = facts.rows("injuries")
    this = [r for r in rows if r["known"] == cut]
    final = final_teams(this, kick, cut[1], now)
    new = [r for r in rows if r["known"] != cut]
    for r in this:
        f = final.get(r.get("team"))
        new.append(r if f is None or r.get("final", 1) == f else dict(r, final=f))
    if statuses:
        import matrix as M
        latest = {}
        for r in sorted(this, key=lambda r: r.get("utc") or ""):
            k = kick.get(r.get("team"))
            if r.get("pid") and (k is None or not r.get("utc") or _utc(r["utc"]) < k[0]):   # never a post-kickoff line
                latest[r["pid"]] = r
        report = {p: (r.get("status"), r.get("practice")) for p, r in latest.items()}
        before = dict(report)
        M.merge_live_report(report, statuses, id_map or {})
        sl_of = {g: s for s, g in (id_map or {}).items()}
        for pid, (st, prac) in sorted(report.items()):
            if before.get(pid) == (st, prac):
                continue
            team = (latest.get(pid) or {}).get("team") or (teams or {}).get(pid)
            if team not in kick:
                continue
            ko, gid = kick[team]
            if now is not None and now >= ko:      # kicked off: the pre-game report stands (decision 3)
                continue
            t = min(now, ko - STATUS_LEAD) if now is not None else ko - STATUS_LEAD
            base = latest.get(pid) or {"pid": pid, "team": team, "game_id": gid, "season": cut[0], "week": cut[1]}
            body = (statuses.get(sl_of.get(pid)) or {}).get("injury_body_part")
            rec = dict(base, known=cut, utc=_iso(t), status=st, practice=prac, final=final.get(team, 0))
            if body and not rec.get("injury"):
                rec["injury"] = body
            new.append(rec)
    out.add("injuries", facts.cls("injuries") if "injuries" in facts.sources() else "report", new)
    return out


# ---------------------------------------------------------------------------------------------- universe
def _champ_mod():
    FS.discover()
    return sys.modules["fsg_champ"]


def champion_rows(U, season, week, statuses=None, champ=None) -> list:
    """Decision 4: the champion's rows of the week as the board makes them (statuses merged when given)."""
    CH = _champ_mod()
    kw = {"sleeper_players": statuses, "live": True} if statuses else {}
    return CH.week_rows_live(U, int(season), int(week), champ=champ, **kw)


def attach_champion(facts, rows, champ=None) -> list:
    """The champion's rows into `facts` (an overlay) as the `champ` source for their weeks; returns pw id rows."""
    CH = _champ_mod()
    c = champ or CH.Champion()
    recs, ids = c.records(rows)
    weeks = {(r["season"], r["week"]) for r in recs}
    keep = [r for r in facts.rows(CH.SOURCE) if (r["season"], r["week"]) not in weeks]
    facts.add(CH.SOURCE, "pregame", keep + recs, index=("pid",))
    return ids


def week_universe(facts, season, week, pw_rows) -> dict:
    U = FS.default_universe(facts, int(season))
    out = {t: [r for r in U[t] if r["week"] == int(week)] for t in ("tw", "gm")}
    out["pw"] = list(pw_rows)
    return {t: sorted(rs, key=FS._keyfn(t)) for t, rs in out.items()}


# ---------------------------------------------------------------------------------------------- rows
def _compute(facts, feats, rows, table):
    return FS.compute(facts, feats, rows, table) if feats and rows else {n: [] for f in feats for n in f.names}


def live_rows(U, season, week, statuses=None, facts=None, reg=None, groups=None, pw_rows=None, champ_rows=None,
              now=None, champ=None, log=None) -> dict:
    """Every registered feature for (season, week) on the live facts (decisions 1-5)."""
    t0 = time.time()
    reg = registry(reg)
    tim, notes = {}, []
    if facts is None:
        import fs_build
        facts = fs_build.load([season], fetch=False, log=log)
        tim["facts"] = time.time() - t0
    now = now if now is not None else _dt.datetime.now(UTC)
    id_map = getattr(U, "id_map", None) if U is not None else None
    t = time.time()
    base = overlay(facts)
    if pw_rows is None:
        if champ_rows is None:
            champ_rows = (champion_rows(U, season, week, statuses, champ) if int(week) > 1 else [])
        tim["champion_rows"] = time.time() - t
        if int(week) == 1:
            CH = _champ_mod()
            c = champ or CH.Champion()
            CH.attach(base, [season], champ=c)
            pw_rows = CH.week1_rows(base, int(season), c)
        else:
            pw_rows = attach_champion(base, champ_rows, champ)
    elif champ_rows is not None:
        attach_champion(base, champ_rows, champ)
    teams = {r["pid"]: r["team"] for r in pw_rows}
    t = time.time()
    lf = live_facts(base, season, week, statuses, id_map, now, teams)
    tim["live_facts"] = time.time() - t
    R = week_universe(lf, season, week, pw_rows)
    gs = set(groups) if groups else None
    tables = {}
    for tb in FS.TABLES:
        feats = [f for f in reg.by(table=tb) if gs is None or f.group in gs]
        t = time.time()
        tables[tb] = {"rows": R[tb], "cols": _compute(lf, feats, R[tb], tb)}
        tim[f"compute_{tb}"] = time.time() - t
    tim["total"] = time.time() - t0
    return {"season": int(season), "week": int(week), "registry_hash": registry_hash(reg), "tables": tables,
            "timings": tim, "notes": notes, "facts": lf}


def fast_rows(prev, U, season, week, statuses=None, facts=None, reg=None, champ_rows=None, now=None,
              pw_rows=None, champ=None) -> dict:
    """Decision 6: status_dependent features recomputed on the new statuses; the rest copied from `prev`."""
    t0 = time.time()
    reg = registry(reg)
    if (prev["season"], prev["week"]) != (int(season), int(week)):
        raise ValueError("the fast path reuses a result of the same season and week")
    if prev.get("registry_hash") != registry_hash(reg):
        raise ValueError("the registry changed since the previous result: run live_rows")
    facts = facts if facts is not None else prev["facts"]
    now = now if now is not None else _dt.datetime.now(UTC)
    tim, notes = {}, []
    base = overlay(facts)
    legacy_fresh = champ_rows is not None
    if pw_rows is None:
        if champ_rows is not None:
            pw_rows = attach_champion(base, champ_rows, champ)
        else:
            pw_rows = prev["tables"]["pw"]["rows"]
            notes.append("legacy: copied from the previous result (no fresh champion rows passed)")
    elif champ_rows is not None:
        attach_champion(base, champ_rows, champ)
    teams = {r["pid"]: r["team"] for r in pw_rows}
    id_map = getattr(U, "id_map", None) if U is not None else None
    t = time.time()
    lf = live_facts(base, season, week, statuses, id_map, now, teams)
    tim["live_facts"] = time.time() - t
    R = week_universe(lf, season, week, pw_rows)
    tables = {}
    for tb in FS.TABLES:
        t = time.time()
        rows = R[tb]
        kf = FS._keyfn(tb)
        old = prev["tables"][tb]
        oidx = {kf(r): i for i, r in enumerate(old["rows"])}
        feats = reg.by(table=tb)
        redo = [f for f in feats if f.status_dependent or (legacy_fresh and f.legacy)]
        keep = [f for f in feats if f not in redo]
        cols = _compute(lf, redo, rows, tb)
        new_i = [i for i, r in enumerate(rows) if kf(r) not in oidx]
        full = _compute(lf, keep, [rows[i] for i in new_i], tb) if new_i else {}
        pos_of = {i: j for j, i in enumerate(new_i)}
        for f in keep:
            for n in f.names:
                src = old["cols"].get(n)
                cols[n] = [full[n][pos_of[i]] if i in pos_of else (src[oidx[kf(r)]] if src is not None else None)
                           for i, r in enumerate(rows)]
        tables[tb] = {"rows": rows, "cols": cols}
        tim[f"compute_{tb}"] = time.time() - t
        if new_i:
            notes.append(f"{tb}: {len(new_i)} rows not in the previous result, computed in full")
    tim["total"] = time.time() - t0
    return {"season": int(season), "week": int(week), "registry_hash": registry_hash(reg), "tables": tables,
            "timings": tim, "notes": notes, "facts": lf}


def next_week_rows(U, season, week, facts=None, reg=None, now=None, **kw) -> dict:
    """Decision 7: rows for week + 1 (Future lineups): the same call, no statuses."""
    return live_rows(U, season, int(week) + 1, None, facts=facts, reg=reg, now=now, **kw)


# ---------------------------------------------------------------------------------------------- join, neutral
def join(result, pos=None, reg=None) -> list:
    """pw rows (of `pos`) with their team's t_*, the opponent's d_* as o_*, the game's g_* and every x_* formula."""
    reg = registry(reg)
    T = result["tables"]
    tw, gm = T["tw"], T["gm"]
    tw_i = {(r["season"], r["week"], r["team"]): i for i, r in enumerate(tw["rows"])}
    gm_i = {r["game_id"]: i for i, r in enumerate(gm["rows"])}
    tcols = {n: v for n, v in tw["cols"].items() if n.startswith("t_")}
    dcols = {"o_" + n[2:]: v for n, v in tw["cols"].items() if n.startswith("d_")}
    out = []
    pw = T["pw"]
    for i, r in enumerate(pw["rows"]):
        if pos and r.get("pos") != pos:
            continue
        row = {k: r.get(k) for k in FS.KEYS["pw"] + FS.IDS["pw"] + ("kickoff_utc",)}
        for n, v in pw["cols"].items():
            row[n] = v[i]
        ti = tw_i.get((r["season"], r["week"], r["team"]))
        oi = tw_i.get((r["season"], r["week"], r.get("opp")))
        gi = gm_i.get(r.get("game_id"))
        for n, v in tcols.items():
            row[n] = None if ti is None else v[ti]
        for n, v in dcols.items():
            row[n] = None if oi is None else v[oi]
        for n, v in gm["cols"].items():
            row[n] = None if gi is None else v[gi]
        formulas(row, reg)
        out.append(row)
    return out


def formulas(row, reg=None):
    reg = registry(reg)
    for n, x in reg.inter.items():
        ps = x["positions"]
        row[n] = None if ps is not None and row.get("pos") not in ps else FS.eval_formula(x["formula"], row)
    return row


def league_values(result) -> dict:
    """Decision 8: the league mean of every g_* (over the result's games) and of every d_* as o_* (over its teams)."""
    out = {}
    for tb, ren in (("gm", lambda n: n), ("tw", lambda n: "o_" + n[2:] if n.startswith("d_") else n)):
        for n, vals in result["tables"][tb]["cols"].items():
            xs = [v for v in vals if v is not None]
            out[ren(n)] = sum(xs) / len(xs) if xs else None
    return out


T_G_FIXED = {"t_g_home": 0.5, "t_g_wp": 0.5, "t_g_spread": 0.0, "t_g_li": 0.0, "t_g_rest_diff": 0.0,
             "t_g_fav7": 0.0, "t_g_dog7": 0.0}
G_FIXED = {"g_spread_home": 0.0, "g_spread_abs": 0.0, "g_home_wp": 0.5}


def neutral(row, league=None, reg=None) -> dict:
    """Decision 8: a copy of a joined row on a neutral game (league: `league_values`; without it the columns that
    need a league mean are null)."""
    import later_weeks as LW
    L = league or {}
    r = LW.neutral_row(row) if "implied" in row else dict(row)
    for n in ("implied", "opp_implied", "spread", "total", "li", "opp_allowed"):
        if n in r and row.get(n) is None:     # a legacy column not applicable to his position stays null
            r[n] = None
    imp0 = row.get("implied")
    if r.get("om_k_imp2") is not None and isinstance(imp0, (int, float)) and imp0:
        r["om_k_imp2"] = row["om_k_imp2"] * (LW.NEUTRAL_IMPLIED / imp0) ** 2
    if "def_nq_late" in r and r["def_nq_late"] is not None:
        r["def_nq_late"] = 0.0
    total = L.get("g_total")
    for n in list(r):
        if n.startswith("g_"):
            r[n] = G_FIXED[n] if n in G_FIXED else L.get(n)
        elif n.startswith("o_"):
            r[n] = None if n.endswith("_id") else 0.0 if n.endswith("_d") else L.get(n)
        elif n.startswith("t_g_"):
            if n in T_G_FIXED:
                r[n] = T_G_FIXED[n]
            elif n in ("t_g_implied", "t_g_opp_implied"):
                r[n] = None if total is None else total / 2
            else:
                r[n] = L.get(n)
    r.update(home=0.5, opp=None, game_id=None)
    for n in [n for n in r if n.startswith("x_")]:
        del r[n]
    return formulas(r, reg)


# ---------------------------------------------------------------------------------------------- T7
def _num_eq(a, b, tol=1e-9) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


def stored_week(season, week, root=None, tables=FS.TABLES) -> dict:
    """The stored rows of one week: {table: {"rows": [id rows], "cols": {...}}} (only current parts)."""
    out = {}
    for tb in tables:
        ids, cols = FS.read_table(tb, season, None, root)
        if not ids:
            out[tb] = {"rows": [], "cols": {}}
            continue
        n = len(next(iter(ids.values())))
        sel = [i for i in range(n) if ids["week"][i] == week] if "week" in ids else []
        out[tb] = {"rows": [{k: ids[k][i] for k in ids} for i in sel],
                   "cols": {c: [v[i] for i in sel] for c, v in cols.items()}}
    return out


def history_week(facts, season, week, reg=None, universe_fn=None) -> dict:
    """The history path's rows of one week computed in memory, as `features_store.build` would store them."""
    reg = registry(reg)
    U = universe_fn(facts, season) if universe_fn else reg.rows(facts, season)
    out = {}
    for tb in FS.TABLES:
        rows = sorted((r for r in U.get(tb, []) if r.get("week", week) == week), key=FS._keyfn(tb))
        if tb == "gm":
            rows = [r for r in rows if r["week"] == week]
        out[tb] = {"rows": rows, "cols": _compute(facts, reg.by(table=tb), rows, tb)}
    return out


def compare(live, stored, tables=FS.TABLES) -> dict:
    """{"keys": {table: (only live, only stored)}, "cols": {name: {"n", "rows", "examples"}}} on rows both hold."""
    res = {"keys": {}, "cols": {}, "rows": {}}
    for tb in tables:
        kf = FS._keyfn(tb)
        a = {kf(r): i for i, r in enumerate(live[tb]["rows"])}
        b = {kf(r): i for i, r in enumerate(stored[tb]["rows"])}
        res["keys"][tb] = (sorted(set(a) - set(b)), sorted(set(b) - set(a)))
        both = sorted(set(a) & set(b))
        res["rows"][tb] = len(both)
        names = set(live[tb]["cols"]) | set(stored[tb]["cols"])
        for n in sorted(names):
            la, sb = live[tb]["cols"].get(n), stored[tb]["cols"].get(n)
            if la is None or sb is None:
                res["cols"][n] = {"n": len(both), "rows": len(both), "examples": ["column missing on one side"]}
                continue
            bad = [(k, la[a[k]], sb[b[k]]) for k in both if not _num_eq(la[a[k]], sb[b[k]])]
            if bad:
                res["cols"][n] = {"n": len(both), "rows": len(bad), "examples": bad[:3]}
    return res


class CacheOnly:
    """A sources.Fetcher that never refreshes (the shared cache is read only here)."""

    def __new__(cls):
        import sources as SRC

        class _F(SRC.Fetcher):
            def _csv(self, label, url, max_age=0, keep=None, where=None):
                return super()._csv(label, url, max_age=1e12, keep=keep, where=where)
        return _F()


def cache_universe(current=None):
    """matrix.Universe on the cache only (the league file in .cache; no network)."""
    import matrix as M
    import protocol as P
    import sources as SRC
    cfg = json.loads((FS.ROOT / "config.json").read_text())
    league = json.loads((SRC.CACHE / f"sleeper_league_{cfg['league_id']}.json").read_text())
    return M.Universe(CacheOnly(), int(current or P.CURRENT), league)


def cached_statuses(U) -> dict:
    """{Sleeper id: {"injury_status", "injury_body_part"}} from the cached daily player file (timings, offline)."""
    import sources as SRC
    p = SRC.CACHE / "sleeper_players.json"
    if not p.exists():
        return {}
    players = json.loads(p.read_text())
    return {sid: {"injury_status": sp.get("injury_status"), "injury_body_part": sp.get("injury_body_part")}
            for sid, sp in players.items() if sid in getattr(U, "id_map", {})}


def _peak_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["parity", "time"])
    ap.add_argument("season", type=int)
    ap.add_argument("week", type=int)
    ap.add_argument("--root", default=None)
    ap.add_argument("--last-week", type=int, default=None, help="parity: champion rows to this week (current season)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--now", default=None, help="time: the build's time (ISO UTC), default the clock")
    a = ap.parse_args(argv)
    import fs_build
    reg = registry()
    t0 = time.time()
    facts = fs_build.load([a.season], fetch=False)
    print(f"facts {time.time() - t0:.1f} s, peak {_peak_gb():.2f} GB", flush=True)
    t = time.time()
    U = cache_universe()
    print(f"universe {time.time() - t:.1f} s, peak {_peak_gb():.2f} GB", flush=True)
    if a.cmd == "parity":
        CH = _champ_mod()
        kick = _kickoffs(facts, a.season, a.week)
        now = max(ko for ko, _ in kick.values())
        tf = time.time()
        trunc = facts.truncated(a.season, a.week)
        print(f"truncated facts {time.time() - tf:.1f} s", flush=True)
        if a.root or a.last_week is None:
            stored = stored_week(a.season, a.week, a.root)
        else:
            cfg = CH.Config(last_week={a.season: a.last_week})
            hf = overlay(facts)
            CH.attach(hf, [a.season], cfg=cfg)
            stored = history_week(hf, a.season, a.week, reg)
        t = time.time()
        live = live_rows(U, a.season, a.week, None, facts=trunc, reg=reg, now=now)
        print(f"live rows {time.time() - t:.1f} s {json.dumps({k: round(v, 1) for k, v in live['timings'].items()})}")
        res = compare(live["tables"], stored)
        for tb in FS.TABLES:
            ol, os_ = res["keys"][tb]
            print(f"{tb}: {res['rows'][tb]} rows in both; only live {len(ol)} {ol[:3]}; only stored {len(os_)} "
                  f"{os_[:3]}")
        print(f"columns differing: {len(res['cols'])}")
        for n, d in sorted(res["cols"].items()):
            print(f"  {n}: {d['rows']} of {d['n']} rows; e.g. {d['examples'][:2]}")
        legacy = {n for f in reg.features if f.legacy for n in f.names}
        r3 = {tb: {"rows": T["rows"], "cols": {n: ([None if v is None else round(v, 3) for v in vals]
                                                     if n in legacy else vals) for n, vals in T["cols"].items()}}
              for tb, T in live["tables"].items()}
        res3 = compare(r3, stored)
        print(f"after rounding the live legacy columns to 3 decimals (matrix.pack's rule): {len(res3['cols'])} differ")
        for n, d in sorted(res3["cols"].items()):
            print(f"  {n}: {d['rows']} of {d['n']} rows; e.g. {d['examples'][:2]}")
        res["after_pack_rounding"] = res3["cols"]
        if a.out:
            Path(a.out).write_text(json.dumps(res, default=str, indent=1))
    else:
        t = time.time()
        now = _utc(a.now) if a.now else None
        live = live_rows(U, a.season, a.week, None, facts=facts, reg=reg, now=now)
        print(f"full {time.time() - t:.1f} s {json.dumps({k: round(v, 2) for k, v in live['timings'].items()})}")
        st = cached_statuses(U)
        t = time.time()
        fr = fast_rows(live, U, a.season, a.week, st, facts=facts, reg=reg, now=now)
        print(f"fast {time.time() - t:.1f} s {json.dumps({k: round(v, 2) for k, v in fr['timings'].items()})} "
              f"({len(st)} statuses, the cached player file's) {fr['notes']}")
        changed = compare(fr["tables"], live["tables"])["cols"]
        print(f"fast vs full without statuses: {len(changed)} columns move: "
              f"{ {n: d['rows'] for n, d in sorted(changed.items())} }")
        t = time.time()
        nx = next_week_rows(U, a.season, a.week, facts=facts, reg=reg, now=now)
        print(f"next week {time.time() - t:.1f} s {json.dumps({k: round(v, 2) for k, v in nx['timings'].items()})}; "
              f"pw {len(nx['tables']['pw']['rows'])}")
        n = sum(len(v["rows"]) for v in live["tables"].values())
        print(f"rows {n}; pw {len(live['tables']['pw']['rows'])}; peak {_peak_gb():.2f} GB")
        rows = join(live, "WR", reg)
        lg = league_values(live)
        r = max((r for r in rows if r.get("implied") is not None), key=lambda r: r.get("p_target_share_h4") or 0)
        nr = neutral(r, lg, reg)
        show = [n for n in sorted(r) if n.startswith(("g_", "t_g_", "x_")) or n in (
            "home", "opp", "implied", "spread", "total", "li", "opp_implied", "opp_allowed", "snap_x_imp", "opp_x_imp",
            "om_opp_x_imp", "om_xpts_imp_q", "om_xpts_imp_cq", "wind", "o_man_best", "o_dr_ypa_s", "o_pa_wr_s",
            "o_pa_wr_s_d", "p_target_share_h4", "t_vol_att_g_s")]
        print(f"neutral check: {r['pid']} {r['team']} v {r['opp']}")
        for n in show:
            print(f"  {n}: {r.get(n)} -> {nr.get(n)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
