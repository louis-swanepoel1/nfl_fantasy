#!/usr/bin/env python3
"""fs_build.py: the one load call of the feature store (design: reports/foundation_design.md 3.1, 3.5, 3.8; Phase 2
job 9).

    load(seasons, history=True, cache_dir=None, fetch=True, log=None, timings=None) -> features_store.Facts
    build(facts, seasons, **kw) -> {"written", "skipped", "removed"}   features_store.build a season at a time

The complete facts for a season span: `fs_facts.load` (every base source, history from 2019 and PFR from 2018), then
the three fact modules that build on it, each given the history seasons it needs:

    fs_facts_pbp.add      play-by-play role facts, 2019 .. last (job 6 found that play-by-play given only the built
                          season leaves every last-season window of team.py's d_tmix_* null)
    fs_facts_game.add     def_game, proe_team, qbr, fixtures (it spans 2019 .. last itself)
    fs_facts_scheme.add   scheme facts and play callers, 2018 .. last (participation from 2018; it reads the
                          schedule and pfr_def loaded above)

The store's CLI (`features_store.py build ...`) and the live rows (`fs_live`) call this, so a build never runs on
partial facts. `loader_version` gains `+complete-<VERSION>` and the three fact modules' VERSIONs, so a part built
from partial facts, or before a fact module changed, is never fresh.

Decisions:
 1. `history=False` (tests, quick checks) starts every module at the first asked-for season.
 2. `fetch` is passed to every module (each fetches only what its own docstring says it may; the play-by-play module
    refreshes the current season's file when it lags the stats).
 3. Each module's report of what it lacked (seasons without play-by-play, participation, FTN, ...) is kept on the
    facts as `fs_absent` ({module: report}) and logged.
 5. Freshness (`freshness`, `stale_warnings`): a source published after the stats (snap counts, expected points,
    PFR, NGS, QBR, the play-by-play and what is built from it) whose newest game is behind the stats' newest
    played games is read through its last published games (features_store `AsOf.published`), so one that stops
    updating would shift windows back and freeze h2/h4 without a sound. `load` therefore measures, per source,
    the current season's played games (stats) kicking off after its newest game, and how many days ago the
    oldest of them kicked off. Every source's lag is logged (through `log`, else stderr when one is stale); a
    source missing a game played more than STALE_DAYS (8) days ago is stale, and `stale_warnings` words it for
    the page (the normal lag is hours to 5 days: snap counts for Sunday's games came out on Friday in 2026).
 4. `build` runs `features_store.build` one season at a time and clears `facts.memo` between them: the memo holds
    per-season state (the groups' caches are keyed by the as-of week), so a season's entries are dead weight in
    the next. On 2024-25, every group: peak 2.87 -> 2.63 GB, every part byte-identical (decompressed). The store's
    CLI (`features_store.main`) calls it (job 10).
Standard library only."""
from __future__ import annotations

import datetime as _dt
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_facts as FF  # noqa: E402
import fs_facts_game as FG  # noqa: E402
import fs_facts_pbp as FP  # noqa: E402
import fs_facts_scheme as FSC  # noqa: E402

VERSION = "1"
# decision 5: the sources read through their last published games, with the page's name for each
LATE_SOURCES = {"snaps": "Snap counts", "usage_ep": "Expected-points usage", "pfr_pass": "PFR advanced stats",
                "pfr_rush": "PFR advanced stats", "pfr_rec": "PFR advanced stats", "ngs_pass": "Next Gen Stats",
                "ngs_rush": "Next Gen Stats", "ngs_rec": "Next Gen Stats", "qbr": "ESPN QBR",
                "pbp_team": "Play-by-play", "pbp_player": "Play-by-play", "def_game": "Play-by-play",
                "proe_team": "Play-by-play"}
STALE_DAYS = 8


def loader_version() -> str:
    """fs_facts' version, this module's and each fact module's (a change to any rebuilds every part)."""
    return f"{FF.LOADER_VERSION}+complete-{VERSION}+{FP.VERSION}+{FG.VERSION}+{FSC.VERSION}"


def spans(seasons, history=True) -> dict:
    """{module: [seasons]} each fact module is given."""
    seasons = sorted({int(s) for s in seasons})
    first, last = seasons[0], seasons[-1]
    return {"pbp": list(range(min(FF.FIRST, first) if history else first, last + 1)),
            "game": list(range(first, last + 1)),          # fs_facts_game adds its own history from 2019
            "scheme": list(range(min(FSC.PART_FIRST, first) if history else first, last + 1))}


def load(seasons, history=True, cache_dir=None, fetch=True, log=None, timings=None):
    """Every fact the registered groups read, for `seasons` and their history. `timings` receives seconds per step."""
    timings = timings if timings is not None else {}
    sp = spans(seasons, history)
    t0 = time.time()
    facts = FF.load(seasons, history=history, cache_dir=cache_dir, fetch=fetch, log=log)
    timings["fs_facts"] = time.time() - t0
    absent = {}
    t = time.time()
    absent["pbp"] = FP.add(facts, sp["pbp"], cache_dir=cache_dir, fetch=fetch, log=log)
    timings["pbp"] = time.time() - t
    t = time.time()
    absent["game"] = FG.add(facts, sp["game"], cache_dir=cache_dir, fetch=fetch, log=log)
    timings["game"] = time.time() - t
    t = time.time()
    absent["scheme"] = FSC.add(facts, sp["scheme"], cache_dir=cache_dir, fetch=fetch, log=log)
    timings["scheme"] = time.time() - t
    facts.loader_version = loader_version()
    facts.fs_absent = absent
    if log:
        for k, v in absent.items():
            if v and (not isinstance(v, dict) or any(v.values())):
                log(f"fs_build: {k} lacks {v}")
    try:
        facts.fs_fresh = freshness(facts)
        lines = fresh_lines(facts.fs_fresh)
        stale = any(v["stale"] for v in facts.fs_fresh.values())
        for x in lines if (log or stale) else ():
            (log or (lambda m: print(m, file=sys.stderr)))(x)
    except Exception as e:  # noqa: BLE001  (a check, never a reason to fail the load)
        facts.fs_fresh = {}
        if log:
            log(f"fs_build: freshness check failed: {type(e).__name__}: {e}")
    timings["total"] = time.time() - t0
    return facts


def _ko(text):
    try:
        return _dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None


def freshness(facts, now=None, sources=None) -> dict:
    """Decision 5: {source: {"last": (season, week) of its newest game or None, "behind": the current season's
    played games (a player_stats line) kicking off after it, "days": days since the oldest of those kicked off
    (0 when none), "stale": days > STALE_DAYS}} for each source in `sources` (LATE_SOURCES)."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    ko = {}
    for g in facts.rows("schedule"):
        t = _ko(g.get("kickoff_utc")) if g.get("game_id") else None
        if t is not None:
            ko[g["game_id"]] = (t, (g.get("season"), g.get("week")))
    played = {r["game_id"]: r.get("season") for r in facts.rows("player_stats") if r.get("game_id") in ko}
    if not played:
        return {}
    season = max(s for s in played.values() if s is not None)
    games = sorted((ko[g][0], g) for g, s in played.items() if s == season)
    out = {}
    for src in sources or LATE_SOURCES:
        rows = facts.rows(src) if src in facts.sources() else ()
        newest = max((ko[r["game_id"]] for r in rows if r.get("game_id") in ko), default=None)
        after = [(t, g) for t, g in games if newest is None or t > newest[0]]
        days = (now - after[0][0]).total_seconds() / 86400 if after else 0.0
        out[src] = {"last": newest[1] if newest else None, "behind": len(after), "days": round(max(days, 0.0), 1),
                    "stale": days > STALE_DAYS}
    return out


def fresh_lines(fresh) -> list:
    """The build log's lines for `freshness`: one summary, then one line per stale source."""
    if not fresh:
        return []
    out = ["fs_build: sources behind the stats: " + ", ".join(
        f"{s} {v['behind']} games ({v['days']} d)" if v["behind"] else f"{s} 0" for s, v in fresh.items())]
    out += [f"fs_build: STALE {s}: newest game {v['last']}, {v['behind']} played games after it, the oldest "
            f"{v['days']} days ago (bar {STALE_DAYS})" for s, v in fresh.items() if v["stale"]]
    return out


def stale_warnings(facts_or_fresh) -> list:
    """Decision 5's page lines, one per stale source name (plain words), e.g. "Snap counts: no update for 9 days
    (newest: Week 12). The new model reads its older games, so its inputs from this source are out of date."."""
    fresh = getattr(facts_or_fresh, "fs_fresh", facts_or_fresh) or {}
    worst = {}
    for s, v in fresh.items():
        if v.get("stale"):
            name = LATE_SOURCES.get(s, s)
            if name not in worst or v["days"] > worst[name]["days"]:
                worst[name] = v
    out = []
    for name, v in worst.items():
        last = f"newest: Week {v['last'][1]}" if v.get("last") and v["last"][1] else "nothing this season"
        out.append(f"{name}: no update for {int(v['days'])} days ({last}). The new model reads its older games, "
                   "so its inputs from this source are out of date.")
    return out


def build(facts, seasons, groups=None, **kw) -> dict:
    """Decision 4: `features_store.build` a season at a time, `facts.memo` cleared between seasons."""
    import features_store as FS
    out: dict = {}
    for i, s in enumerate(sorted({int(x) for x in seasons})):
        if i:
            facts.memo.clear()
        res = FS.build(facts, [s], groups, **kw)
        for k, v in res.items():
            out.setdefault(k, []).extend(v)
    return out
