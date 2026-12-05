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
 4. `build` runs `features_store.build` one season at a time and clears `facts.memo` between them: the memo holds
    per-season state (the groups' caches are keyed by the as-of week), so a season's entries are dead weight in
    the next. On 2024-25, every group: peak 2.87 -> 2.63 GB, every part byte-identical (decompressed). The store's
    CLI (`features_store.main`) should call it in place of `features_store.build`.
Standard library only."""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_facts as FF  # noqa: E402
import fs_facts_game as FG  # noqa: E402
import fs_facts_pbp as FP  # noqa: E402
import fs_facts_scheme as FSC  # noqa: E402

VERSION = "1"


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
    timings["total"] = time.time() - t0
    return facts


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
