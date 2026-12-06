"""blend_live.py: the blend's healthy value in the live build (Phase 5 job 2; reports/foundation_wirein.md).

One function gives an RB's, WR's or TE's value if he plays, for each kind of week the board values:
    this     this week's game        recipe "this_week" (WR E4+s; TE R3+s, the weekly-rank member always;
                                     RB R3+s when the latest weekly scrape is at most 3 days before the game's
                                     date, else E3+s)
    next     next week's game        recipe "later" (WR E4+s; TE and RB E6+s)
    neutral  a neutral game          recipe "later" (the other half of the weeks after next)
`apply` puts those numbers into the values every consumer already reads (model.Ctx.matrix_values,
pregame_values and next_values, matrix.live's layout), so the board, Ctx.live_values, Ctx.ros_live,
later_weeks, Future lineups, waivers and trades follow with no second path:
    healthy  the blend's median (shifted)                  value  healthy x the row's chance of playing
    mean     unshifted blend + own_model's mean - median, floored at 0 (sums, rest of season)
    neutral  the blend's mean on a neutral game            recipe the series that made the number ("E4+s")
Everything else in an entry (chance of playing, its basis, status, own_model's factor table and own number,
the volume model's base) is own_model's as before, so the chance of playing, absence pricing, return curves,
ranges and the QB layers apply on top exactly as today. Only `healthy`, `mean`, `value`, `neutral` and
`recipe` change (KEEP is the whitelist): no member, series, rank column or backfield share leaves this module.

Switch: data/blend_switch.json, per position (RB, WR, TE); all off = nothing loaded, the values untouched.
QB, K and DEF never pass through here.

Fail soft, owner first: any failure for a position (no or refused export, stale export in sample, facts or
rows unavailable, the memory guard, too few rows blended) leaves that position on own_model and adds one
plain-words line to the board's warnings. A single row the blend can't score keeps own_model's number.

Cost: a full build loads the feature store's facts (fs_build.load, about a minute and 3 GB), makes this
week's and next week's rows (fs_live) and scores them; it keeps every member number in the cache
(blend_live_<season>_<week>.json, private: rank-derived numbers never leave .cache). A team-news build
(FAST_BUILD=1) loads nothing: it re-reads that copy and recomputes each recipe with today's own_model
number as the champion member (team news moves own_model; the other members are the full build's), with a
warning when the copy is over 30 hours old, as next week's projections do. Standard library only."""
from __future__ import annotations

import hashlib
import json
import math
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SWITCH = ROOT / "data" / "blend_switch.json"
POSITIONS = ("RB", "WR", "TE")
KINDS = ("this", "next", "neutral")
RECIPE = {"this": "this_week", "next": "later", "neutral": "later"}
RANK_MAX_AGE = {"RB": 3, "TE": None}     # owner, 6 Dec 2026: RB's rank member only on a fresh scrape; TE always
KEEP = ("median", "mean", "recipe")      # all that leaves the scorer for the board
SPLIT_COLS = ("om_lead", "om_g")         # the RB stack's split columns (blend_model._split), kept for a fast build
CACHE_STALE = timedelta(hours=30)
MIN_AVAIL_GB = 3.5                       # the facts load needs about 3 GB
MIN_SHARE = 0.80                         # a position whose values the blend covers less than this stays on own_model


class Unavailable(RuntimeError):
    """The blend can't serve this build (the message is the board's warning, in plain words)."""


def load_switch(path: Path | None = None) -> dict:
    """{pos: bool} for RB, WR and TE; a missing or unreadable file is all off."""
    try:
        pos = json.loads(Path(path or SWITCH).read_text()).get("positions") or {}
    except (OSError, ValueError, AttributeError):
        pos = {}
    return {p: pos.get(p) is True for p in POSITIONS}


def _avail_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 / 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def _peak_gb() -> float | None:
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024
    except Exception:  # noqa: BLE001
        return None


def _finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def export_sha(pos: str) -> str | None:
    import blend_model as BM
    try:
        return hashlib.sha256((BM.model_path(pos) / BM.MANIFEST).read_bytes()).hexdigest()[:16]
    except OSError:
        return None


# ---------------------------------------------------------------------------------------------- one function
def healthy(model, rows, kind, champ=None, ecr=None, now=None, warnings=None) -> dict:
    """THE blended healthy value: {row pid: {"median", "mean", "recipe", "_m", "_x"}} for one position's rows of
    one kind (this / next / neutral). champ: {pid: (median, mean)}, own_model's healthy numbers (the champion
    member); a row without one uses the export's champion (the neutral game). Rows are copied (add_ranks writes
    into them). "_m" (members) and "_x" (split columns) are for the private fast-build copy only (finish)."""
    import blend_model as BM
    rows = [dict(r) for r in rows]
    pos = model.pos
    if kind == "this" and BM.RANK_COLS.get(pos):
        BM.add_ranks(rows, ecr, pos, now=now, key=lambda r: r.get("sleeper_id"),
                     max_age_days=RANK_MAX_AGE.get(pos), warnings=warnings)
    state, warn, _ = model.state_check(rows)
    if warnings is not None:
        warnings.extend(warn)
    champ = champ or {}
    out = {}
    for r in rows:
        pid = str(r.get("pid"))
        mem, cm = model.member_numbers(r, champ.get(pid), state)
        x = {c: r.get(c) for c in SPLIT_COLS}
        res = finish(model, mem, cm, x, kind)
        if res:
            out[pid] = dict(res, _m=mem, _cm=cm, _x=x)
    return out


def finish(model, mem, cm, x, kind) -> dict | None:
    """{"median", "mean", "recipe"} from member numbers (a fresh champion may replace mem["champ"] and cm), or
    None when the recipe has no finite number."""
    o = model.from_members(mem, cm, x, RECIPE[kind])
    top = o[RECIPE[kind]]
    med, mean = top["median"], top["mean"]
    if not _finite(med):
        return None
    if not _finite(mean):
        mean = med
    return {"median": med, "mean": mean, "recipe": f"{top['series']}+s"}


# ---------------------------------------------------------------------------------------------- rows
def facts_rows(U, season, wk, statuses, now, next_week=True) -> dict:
    """{kind: {pos: [joined rows]}} from the feature store's facts: this week's (statuses merged where the
    game hasn't kicked off), each of them on a neutral game, and next week's (no statuses)."""
    import fs_build
    import fs_live as L
    gb = _avail_gb()
    if gb is not None and gb < MIN_AVAIL_GB:
        raise Unavailable(f"only {gb:.1f} GB of memory free (the feature rows need {MIN_AVAIL_GB:g})")
    reg = L.registry()
    facts = fs_build.load([season], fetch=True)
    res = L.live_rows(U, season, wk, statuses, facts=facts, reg=reg, now=now)
    out = {k: {} for k in KINDS}
    lg = L.league_values(res)
    for p in POSITIONS:
        out["this"][p] = L.join(res, p, reg)
        out["neutral"][p] = [L.neutral(r, lg, reg) for r in out["this"][p]]
    del res
    if next_week:
        nx = L.next_week_rows(U, season, wk, facts=facts, reg=reg, now=now)
        for p in POSITIONS:
            out["next"][p] = L.join(nx, p, reg)
        del nx
    del facts
    return out


def load_models(positions, season, wk, row_cols=None) -> tuple[dict, dict]:
    """({pos: Blend}, {pos: why not}) for the positions switched on. Refused (that position stays on own_model):
    another position or format, an export in sample or of another season (blend_model.build_check), a champion
    member that is not today's own_model (champion_version), and, on a full build, any export column the live
    rows lack. A registry hash that differs (the store's code changed since the weekly fit: the legacy group's
    hash folds in every module matrix.py and own_model.py import) is not a refusal (design 3.9:
    fs_live.check_export warns, never errors); it is noted on the model (`registry_changed`) for the build log."""
    import blend_model as BM
    import fs_live as L
    models, why = {}, {}
    try:
        reg = L.registry_hash()
    except Exception:  # noqa: BLE001
        reg = None
    for p in positions:
        try:
            w = []
            expect = {"pos": p, "champion_version": "current"}
            if row_cols is not None:
                expect["columns"] = set(row_cols) | set(BM.RANK_COLS[p]) | {"ecr_wk_inv"}
            m = BM.load(BM.model_path(p), expect=expect, build=(season, wk), warnings=w)
            m.load_warnings = w
            m.registry_changed = reg is not None and m.exp.get("registry_hash") != reg
            models[p] = m
        except Exception as e:  # noqa: BLE001
            why[p] = f"{type(e).__name__}: {e}"
    return models, why


# ---------------------------------------------------------------------------------------------- merge
def champ_of(e: dict | None):
    """own_model's healthy (median, mean) from a values entry, or None where own_model didn't publish it."""
    if not e or e.get("fit") is None or not _finite(e.get("healthy")):
        return None
    return (float(e["healthy"]), float(e["mean"]) if _finite(e.get("mean")) else float(e["healthy"]))


def merged(e: dict, b: dict | None, neutral: dict | None = None) -> dict:
    """A copy of one values entry with the blend's numbers (only KEEP's fields are read from `b`)."""
    out = dict(e)
    if b:
        med, mean = float(b["median"]), float(b["mean"])
        out["healthy"] = round(med, 2)
        out["value"] = round(med * (e.get("p_play") or 0.0), 2)
        out["mean"] = round(max(mean, 0.0), 2)
        out["recipe"] = str(b["recipe"])
    if neutral and out.get("neutral") is not None:
        out["neutral"] = round(max(float(neutral["mean"]), 0.0), 2)
    return out


# ---------------------------------------------------------------------------------------------- the build
def apply(U, season, wk, now, locked_teams, mv, pv, nv, sleeper_players=None, live=True, fast=False,
          cache_dir=None, schedule=None, switch=None, rows_fn=None, ecr_fn=None, positions=None):
    """(matrix_values, pregame_values, next_values, warnings, summary) with the blend's numbers for the
    positions switched on; the inputs themselves are never changed. With every position off the three dicts
    are returned as they came (the same objects) and nothing is loaded. positions: {Sleeper id: position}
    (default: sleeper_players' "position"), which decides a player's switch and his position's coverage.
    rows_fn / ecr_fn: tests' sources of rows ({kind: {pos: rows}}) and ranks."""
    switch = load_switch() if switch is None else switch
    on = [p for p in POSITIONS if switch.get(p)]
    if not on:
        return mv, pv, nv, [], None
    t0 = time.time()
    if positions is None:
        positions = {sid: sp.get("position") for sid, sp in (sleeper_players or {}).items() if isinstance(sp, dict)}
    warnings, summary = [], {"positions": on, "fast": bool(fast), "counts": {}, "recipes": {}}
    path = Path(cache_dir) / f"blend_live_{season}_{wk:02d}.json" if (live and cache_dir) else None
    models = why_m = None
    try:
        if fast and live:
            kept, why = _read_copy(path, season, wk, now)
        else:
            kept, why = _full(U, season, wk, now, locked_teams, mv, pv, nv, sleeper_players, live, on, schedule,
                              rows_fn, ecr_fn, warnings, summary), None
            models, why_m = kept.pop("_models"), dict(kept["why"])
            if path is not None:
                _write_copy(path, season, wk, now, kept)
    except Exception as e:  # noqa: BLE001
        kept, why = None, str(e) if isinstance(e, Unavailable) else f"{type(e).__name__}: {e}"
        if path is not None and not fast:     # a failed full build reads the last full build's copy
            kept, _ = _read_copy(path, season, wk, now)
            if kept is not None:
                warnings.append(f"The model blend failed this build ({why}); its members are from the full "
                                f"build of {kept['_saved_sast']} SAST")
    if kept is None:
        warnings.append(f"Model blend unavailable ({why}): {_names(on)} show our own model alone this build")
        return mv, pv, nv, warnings, dict(summary, fallback=on, why=why)
    if fast and kept.get("_stale"):
        warnings.append(f"Fast build: the model blend's members are from the full build of {kept['_saved_sast']} "
                        f"SAST")
    if models is None:
        models, why_m = load_models([p for p in on if p in kept["pos"]], season, wk)
    for p in on:
        if p not in kept["pos"] or p in why_m:
            warnings.append(f"Model blend unavailable for {p} ({why_m.get(p) or kept.get('why', {}).get(p) or 'no rows'}):"
                            f" {p} shows our own model alone this build")
    for m in models.values():
        warnings.extend(w for w in getattr(m, "load_warnings", []) if w not in warnings)
    summary["registry_changed"] = sorted(p for p, m in models.items() if getattr(m, "registry_changed", False))
    out = {}
    for name, vals, kind in (("mv", mv, "this"), ("pv", pv, "this"), ("nv", nv, "next")):
        out[name] = _merge_kind(vals, kept, kind, models, summary, warnings, name, positions)
    summary["seconds"] = round(time.time() - t0, 1)
    summary["peak_gb"] = _peak_gb()
    return out["mv"], out["pv"], out["nv"], warnings, summary


def _names(ps) -> str:
    ps = list(ps)
    return ps[0] if len(ps) == 1 else ", ".join(ps[:-1]) + " and " + ps[-1]


def _merge_kind(vals, kept, kind, models, summary, warnings, name, positions):
    """vals with the blend's numbers for each player whose position the blend serves; the fast copy's members
    are re-finished with the entry's own champion. A position covering under MIN_SHARE stays own_model."""
    if not vals:
        return vals
    rows = kept[kind]
    neut = kept["neutral"] if kind == "this" else {}
    new, tally = {}, {}
    for sid, e in vals.items():
        p = positions.get(sid) if isinstance(e, dict) else None
        if p not in models or champ_of(e) is None:
            continue
        t = tally.setdefault(p, [0, 0, {}])
        t[0] += 1
        k = rows.get(sid)
        b = None
        if k and k.get("pos") == p:          # scored by his position's export
            mem = dict(k["m"])
            med, mean = champ_of(e)
            mem["champ"] = med
            b = finish(models[p], mem, mean, k["x"], kind)
        if b:
            t[1] += 1
            t[2][b["recipe"]] = t[2].get(b["recipe"], 0) + 1
            nb = neut.get(sid)
            new[sid] = (b, nb if nb and nb.get("pos") == p else None)
    out = dict(vals)
    for p, (n, hit, rec) in tally.items():
        summary["counts"][f"{name}:{p}"] = [hit, n]
        summary["recipes"][f"{name}:{p}"] = rec
        if n and hit / n < MIN_SHARE:
            warnings.append(f"Model blend covers only {hit} of {n} {p} projections ({'next week' if kind == 'next' else 'this week'}):"
                            f" {p} shows our own model alone there this build")
            continue
        if hit < n and name == "mv":
            warnings.append(f"{n - hit} of {n} {p} projections show our own model alone (no blend row for them)")
        for sid, (b, nb) in new.items():
            if positions.get(sid) == p:
                out[sid] = merged(vals[sid], {k: b[k] for k in KEEP}, nb)
    return out


def _full(U, season, wk, now, locked_teams, mv, pv, nv, sleeper_players, live, on, schedule, rows_fn, ecr_fn,
          warnings, summary) -> dict:
    """The full build: rows, models and ranks, every member number (the copy a fast build reuses)."""
    t = time.time()
    statuses = None
    if live and sleeper_players:
        import matrix as M
        statuses = M.without_statuses(sleeper_players, set(locked_teams or ()))   # kicked off: the pre-game report
    rows = (rows_fn or (lambda: facts_rows(U, season, wk, statuses, now, next_week=bool(nv))))()
    summary["rows_s"] = round(time.time() - t, 1)
    cols = set()
    for r in (rows.get("this", {}).get(on[0]) or [])[:1]:
        cols = set(r)
    models, why = load_models(on, season, wk, row_cols=cols or None)
    ecr = None
    if any(p in models and p in ("RB", "TE") for p in on):
        try:
            if ecr_fn is not None:
                ecr = ecr_fn()
            else:
                import ecr_hist
                from sources import CACHE
                ecr = ecr_hist.provider(CACHE, schedule=schedule)
        except Exception as e:  # noqa: BLE001  (then every row takes the rank-free recipe)
            warnings.append(f"Expert-rank history unavailable for the model blend ({type(e).__name__}): RB and TE "
                            f"use the rank-free blend")
    kept = {"pos": [], "why": why, "this": {}, "next": {}, "neutral": {}, "exports": {}}
    champs = {"this": {}, "next": {}}
    for vals, kind in ((mv, "this"), (pv, "this"), (nv, "next")):
        for sid, e in (vals or {}).items():
            c = champ_of(e)
            if c is not None:
                champs[kind].setdefault(sid, c)
    t = time.time()
    for p in on:
        m = models.get(p)
        if m is None:
            continue
        for w in getattr(m, "load_warnings", []):
            if w not in warnings:
                warnings.append(w)
        kept["pos"].append(p)
        kept["exports"][p] = export_sha(p)
        for kind in KINDS:
            prs = rows.get(kind, {}).get(p) or []
            sid_of = {str(r.get("pid")): str(r.get("sleeper_id")) for r in prs if r.get("sleeper_id")}
            ch = {} if kind == "neutral" else {pid: champs[kind][s] for pid, s in sid_of.items() if s in champs[kind]}
            res = healthy(m, [r for r in prs if str(r.get("pid")) in sid_of], kind, ch, ecr, now, warnings)
            for pid, o in res.items():
                sid = sid_of[pid]
                if kind == "neutral":
                    kept["neutral"][sid] = {"mean": o["mean"], "pos": p}
                else:
                    kept[kind][sid] = {"m": dict(o["_m"]), "x": o["_x"], "pos": p}
    summary["score_s"] = round(time.time() - t, 1)
    kept["_models"] = models
    return kept


def _write_copy(path: Path, season, wk, now, kept) -> None:
    try:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"season": season, "week": wk, "saved_at": _iso(now), **kept},
                                  separators=(",", ":"), default=str))
        os.replace(tmp, path)
    except Exception:  # noqa: BLE001  (a fast build then says it has no copy)
        pass


def _read_copy(path, season, wk, now):
    """(the last full build's copy, None) or (None, why)."""
    try:
        kept = json.loads(Path(path).read_text())
        saved = datetime.fromisoformat(kept["saved_at"].replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None, "no full build's blend to reuse"
    if (kept.get("season"), kept.get("week")) != (season, wk):
        return None, "no full build's blend for this week to reuse"
    stale = [p for p in kept.get("pos", []) if kept.get("exports", {}).get(p) != export_sha(p)]
    if stale:
        return None, f"the {_names(stale)} export changed since the last full build"
    kept["_stale"] = now is not None and now - saved > CACHE_STALE
    from sources import sast
    kept["_saved_sast"] = sast(saved)
    return kept, None


def _iso(t) -> str:
    t = t or datetime.now(timezone.utc)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ratio(e: dict | None) -> float:
    """The blend's healthy number over own_model's for one values entry (1.0 where the blend didn't serve it):
    display-only rescaling of own_model's what-if numbers (with_without) to the number the row shows."""
    if not e or not e.get("recipe") or not _finite(e.get("own")) or e["own"] <= 0:
        return 1.0
    return float(e["healthy"]) / float(e["own"])
