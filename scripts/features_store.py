#!/usr/bin/env python3
"""features_store.py: the feature store's core (design: reports/foundation_design.md, section 3).

Two layers. Facts are what each source published, one record per game (or report, snapshot, scrape),
each with the week it belongs to (`known`) and, for dated sources, a UTC time (`utc`). Features are pure
functions of the facts known before a row's kickoff: each is `f(view, row) -> {name: value}`, where
`view` is an `AsOf` that cannot return a later fact.

    python scripts/features_store.py build 2020-2026 [--groups a,b] [--root DIR]
    python scripts/features_store.py manifest [--root DIR]
    python scripts/features_store.py validate [--root DIR]

Public API (what the facts job, the group jobs and the bake-off call):
    Facts(stamps, loader_version).add(source, cls, rows)   rows carry known=(season, week) [+ utc, any ISO offset]
    @feature(group, names, positions, sources, classes, ..., legacy=False)   register a feature (scripts/fsg/*.py)
    interaction("x_name", "a * b")                an x_* formula over pw, t_*, o_* and g_* columns, after the join
    @universe("pw")                               the rows a table has for a season (tw/gm default from schedule)
    AsOf(facts, season, week, kickoff_utc)        records / player_games / team_games / latest / this_week / report /
                                                  game; `view.memo`, a cache scoped to the Facts object
    build(facts, seasons, groups=None, ...)       write .cache/fstore/{table}_{season}__{group}.jsonl.gz + manifest.json
    read_table(table, season, cols=None)          (ids, {col: values}); only current parts, only asked-for columns
    matrix(pos, seasons, cols, impute="none"|"fold_mean", train=None, fill=None)
    truncation_check / poison_check / audit / validate     tests T1, T2, T5, T8 as functions (job 10 reuses them)
    fresh_registry(fsg_dir)                       a registry from freshly executed group modules (T1/T2 use it)

Decisions (where the design left a choice; the simplest reading, recorded here and in the status report):
 1. `known` is the (season, week) the fact belongs to. A fact is visible to a row of (season, week) when its
    week is strictly earlier (the as-of rule, `_n_before`). A record of the row's own week is visible only when
    its source's class is pre-game (`pregame`, `report`, `snapshot`, `static`) and it carries `utc` strictly
    before the row's kickoff. Lagged classes (`lag1`, `ftn`, `season_after`) are lagged by the facts loader
    setting `known` later (e.g. FTN of a Thursday game: known = week + 1; participation: (season, 99)).
    `Facts.add` refuses a post-game record (`game`, `lag1`, `ftn`, `season_after`) whose `known` is before its own
    `season`/`week`, and a `pregame`/`report`/`snapshot` record without `utc` (it could never be seen).
 2. One file per (table, season, group): `{table}_{season}__{group}.jsonl.gz`. That is what makes the build
    resumable per (season, group) and lets group jobs build in parallel. `read_table` merges the parts by key,
    reading a part only when its group is in the manifest with the same hash (a renamed, removed or stale group's
    file is never read; `build` deletes parts of groups no longer registered, and `matrix` refuses a column no
    current part holds). Labels and benchmarks (written by the facts job) use `{table}_{season}.jsonl.gz`.
 3. A part is fresh (skipped) when its header's `registry_hash` (the group's hash: store version, every
    feature's metadata, its function's source and its module's whole file) and `facts_through` (the facts
    loader's `loader_version` and the seasons' stamps) match and its key line equals the universe's.
 4. `built` in the header is the facts stamp, not the wall clock, and gzip's mtime is 0, so an interrupted and
    restarted build writes byte-identical files. Writes are atomic (temp file, then rename).
 5. The header adds `group` and `cov` (non-null share per position) to the design's fields, so the manifest's
    coverage is assembled from headers without re-reading columns.
 6. Line 2 holds the key columns and the table's other id columns.
 7. A pw column not applicable to a row's position is stored as null there; `matrix` refuses it for that position.
 8. `x_*` formulas are arithmetic strings over column names (+ - * /, min, max, abs), kept in the manifest as
    data; a null input or a division by zero gives null. Columns resolve by the design's joins: a tw `d_*` is
    refused directly (in a formula or a matrix) and reached as the opponent's `o_*`.
 9. `fold_mean` needs `train` (a predicate on the row's ids) or a `fill` from an export covering every column
    (a missing one raises unless `train` is given); the fill is the mean of the training rows only, 0.0 when a
    column has no training value. `__na` indicators come with `fold_mean`.
10. Banned names are matched as substrings (`ecr`, `rank`, `dyn`, `adp`, `sleeper`, `proj`, `fantasypros`) and as
    whole tokens (`sl`, `fpros`), as the design's T5 says: a depth-chart order has to be named e.g. `a_depth_ord`,
    a slot share `p_slot_share`.
11. The default tw/gm universe reads the facts source `schedule` (fields game_id, home, away, kickoff_utc);
    pw has no default: a group module registers it with `@universe("pw")` (the champion-parity job).
12. The CLI loads facts with `fs_build.load(seasons) -> Facts`: `fs_facts.load` plus the play-by-play, game and
    scheme fact modules, each with the history seasons it needs (history seasons included).
13. Every `utc` (and every kickoff) is stored as `YYYY-MM-DDTHH:MM:SSZ`, seconds floored. A date without a time
    or a time without an offset is refused: the loader chooses a conservative time.
14. T1 and T2 compare the stored value (one full-season compute, as `build`) with each kickoff slot's rows
    recomputed from facts that slot may not see removed (T1) or poisoned (T2: numbers 1e6, booleans and statuses
    flipped, other text altered; `known`, `utc`, `season`, `week` and indexed ids kept). Each side runs on
    freshly executed group modules and an empty memo, so a module-level cache can't hide a leak; a feature that
    caches uses `view.memo`.
15. A `legacy=True` feature (the champion-parity group) keeps the champion's own names (`om_`, `nw_`, `def_`; not
    `x_`, `y_`, `bm_`, `o_`) and full precision; other columns are rounded to 5 significant digits.
Standard library only."""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import bisect
import gzip
import hashlib
import importlib.util
import inspect
import json
import math
import os
import re
import sys
from pathlib import Path

if __name__ == "__main__":  # group modules import `features_store`: one module, one registry
    sys.modules.setdefault("features_store", sys.modules[__name__])

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / ".cache" / "fstore"
FSG_DIR = Path(__file__).resolve().parent / "fsg"
STORE_VERSION = 1

CLASSES = ("game", "lag1", "ftn", "season_after", "report", "roster_prev", "snapshot", "pregame", "static")
SAME_WEEK = frozenset({"pregame", "report", "snapshot", "static"})   # may be seen in the row's own week, before kickoff
TABLES = ("pw", "tw", "gm")
KEYS = {"pw": ("season", "week", "pid"), "tw": ("season", "week", "team"), "gm": ("game_id",),
        "lb": ("season", "week", "pid"), "bm": ("season", "week", "pid")}
IDS = {"pw": ("pos", "team", "opp", "game_id", "home", "sleeper_id", "in_champ"), "tw": ("opp", "game_id"),
       "gm": ("season", "week", "home_team", "away_team", "kickoff_utc"), "lb": (), "bm": ()}
ENTITY = {"pw": ("p", "q", "a", "k"), "tw": ("t", "d"), "gm": ("g",)}
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
BANNED_WORDS = ("ecr", "rank", "dyn", "adp", "sleeper", "proj", "fantasypros")
BANNED_TOKENS = frozenset({"sl", "fpros"})   # whole `_`-separated tokens: p_sl_pts is Sleeper's projection
BANNED_SOURCES = frozenset({"lb", "bm", "labels", "benchmarks"})
BANNED_IMPORTS = ("ecr_hist", "read_labels", "read_benchmarks")
BANNED_READ_RE = re.compile(r"""read_(?:table|part|header)\s*\(\s*["'](?:lb|bm)["']|["'](?:lb|bm)_\d{4}""")
POISON = 1e6
_FACT_FIELDS = frozenset({"known", "utc", "season", "week"})
POST_GAME = frozenset({"game", "lag1", "ftn", "season_after"})   # never known before the week the record is about
TIMED = frozenset({"pregame", "report", "snapshot"})             # same-week classes: every record carries `utc`
RESERVED = ("x_", "y_", "bm_", "o_")                             # never a stored legacy name


def banned_name(name: str) -> bool:
    return any(w in name for w in BANNED_WORDS) or any(t in BANNED_TOKENS for t in name.split("_"))


_DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_UTC_CACHE: dict = {}


def canon_utc(v) -> str:
    """One UTC format for every time the store compares: `YYYY-MM-DDTHH:MM:SSZ` (seconds floored). ISO strings with
    `Z` or any offset are converted; a date without a time, a time without an offset, or anything unparseable is
    refused (the loader picks a conservative time, e.g. the next day 00:00Z for a date-only scrape)."""
    if isinstance(v, str):
        hit = _UTC_CACHE.get(v)
        if hit is not None:
            return hit
    out = None
    if isinstance(v, _dt.datetime):
        t = v
    elif isinstance(v, str) and not _DATE_ONLY.match(v.strip()):
        text = v.strip()
        if text[-1:] in ("Z", "z"):
            text = text[:-1] + "+00:00"
        try:
            t = _dt.datetime.fromisoformat(text)
        except ValueError:
            t = None
    else:
        t = None
    if t is None:
        raise ValueError(f"utc {v!r}: not an ISO time with a time of day")
    if t.tzinfo is None:
        raise ValueError(f"utc {v!r}: no UTC offset (naive times are ambiguous)")
    out = t.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(v, str):
        _UTC_CACHE[v] = out
    return out


def _visible(cls, r, cut, kickoff) -> bool:
    """The as-of rule restated directly (no bisect), for T1 and T2: is record `r` visible to a row at `cut` whose
    game kicks off at `kickoff` (canonical UTC; "" = no kickoff, so nothing of the week; None = every pre-game
    record of the week)?"""
    if r["known"] < cut:
        return True
    if r["known"] > cut or cls not in SAME_WEEK:
        return False
    return kickoff is None or bool(kickoff and r.get("utc")) and r["utc"] < kickoff


# ---------------------------------------------------------------------------------------------- facts
class Facts:
    """Dated records per source. `add` validates, copies and sorts; the indexes serve the view's accessors.
    `memo` is a cache scoped to this object (a truncated or poisoned copy starts empty): the one legitimate place
    for a feature to cache across rows (`view.memo`)."""
    INDEX = ("pid", "team", "game_id")

    def __init__(self, stamps: dict | None = None, loader_version: str = ""):
        self._src: dict = {}
        self.stamps = dict(stamps or {})   # {season: str}: what the loader read, for the resume check
        self.loader_version = str(loader_version)   # the facts loader's code version, also in `facts_through`
        self.memo: dict = {}

    def add(self, source: str, cls: str, rows, index=INDEX):
        if cls not in CLASSES:
            raise ValueError(f"{source}: unknown class {cls!r}")
        if source in BANNED_SOURCES or banned_name(source):
            raise ValueError(f"{source}: a banned source (ranks, Sleeper's projection, labels, benchmarks)")
        recs = []
        for r in rows:
            r = dict(r)
            k = r.get("known")
            if not (isinstance(k, (list, tuple)) and len(k) == 2):
                raise ValueError(f"{source}: a record without known=(season, week): {r}")
            r["known"] = (int(k[0]), int(k[1]))
            if cls in POST_GAME and r.get("season") is not None and r.get("week") is not None \
                    and r["known"] < (int(r["season"]), int(r["week"])):
                raise ValueError(f"{source}: a {cls} record known {r['known']} before its own week: {r}")
            if r.get("utc") is not None:
                try:
                    r["utc"] = canon_utc(r["utc"])
                except ValueError as e:
                    raise ValueError(f"{source}: {e}") from None
            elif cls in TIMED:
                raise ValueError(f"{source}: a {cls} record without utc (the view could never show it): {r}")
            recs.append(r)
        recs.sort(key=lambda r: (r["known"], r.get("utc") or ""))
        idx = {}
        for f in index:
            d = {}
            for r in recs:
                if r.get(f) is not None:
                    d.setdefault(r[f], []).append(r)
            idx[f] = {v: (rs, [r["known"] for r in rs]) for v, rs in d.items()}
        self._src[source] = {"cls": cls, "all": (recs, [r["known"] for r in recs]), "idx": idx, "index": tuple(index)}
        return self

    def sources(self):
        return sorted(self._src)

    def cls(self, source):
        return self._src[source]["cls"]

    def rows(self, source):
        """Every record of a source, unfiltered. For loaders, universes and tests, never for feature functions."""
        return list(self._src[source]["all"][0]) if source in self._src else []

    def through(self, season: int) -> str:
        return json.dumps({"loader": self.loader_version,
                           "stamps": {str(s): v for s, v in sorted(self.stamps.items()) if int(s) <= season}},
                          sort_keys=True)

    def fork(self) -> "Facts":
        """The same records with an empty memo (the clean side of T1/T2)."""
        out = Facts(self.stamps, self.loader_version)
        out._src = self._src
        return out

    def _derive(self, fn):
        out = Facts(self.stamps, self.loader_version)
        for s, d in self._src.items():
            rows = [x for x in (fn(d["cls"], r, d["index"]) for r in d["all"][0]) if x is not None]
            out.add(s, d["cls"], rows, d["index"])
        return out

    def truncated(self, season: int, week: int, kickoff: str | None = None) -> "Facts":
        """T1: every record a row at (season, week) kicking off at `kickoff` must not see is removed: week > w, the
        week's post-game classes, and (given `kickoff`) the week's pre-game records not dated before it."""
        cut, ko = (season, week), (canon_utc(kickoff) if kickoff else kickoff)
        return self._derive(lambda cls, r, _i: r if _visible(cls, r, cut, ko) else None)

    def poisoned(self, season: int, week: int, kickoff: str, status_field="status") -> "Facts":
        """T2: in every record a row at (season, week, kickoff) must not see, every number becomes 1e6, every
        boolean flips, the status flips (Out <-> Active) and every other text field is altered. `known`, `utc`,
        `season`, `week` and the indexed ids are kept, so a back door still finds the record and reads poison."""
        cut, ko = (season, week), (canon_utc(kickoff) if kickoff else "")

        def poison(cls, r, index):
            if _visible(cls, r, cut, ko):
                return r
            r = dict(r)
            for k, v in r.items():
                if k in _FACT_FIELDS or k in index:
                    continue
                if isinstance(v, bool):
                    r[k] = not v
                elif isinstance(v, (int, float)):
                    r[k] = POISON
                elif isinstance(v, str):
                    if k == status_field:
                        r[k] = "Active" if v == "Out" else "Out"
                    else:
                        r[k] = "~poison~" + v[::-1]
            return r
        return self._derive(poison)


def _n_before(keys: list, cut: tuple) -> int:
    """How many of the sorted `keys` are strictly before `cut`: the as-of rule, in one place."""
    lo, hi = 0, len(keys)
    while lo < hi:
        mid = (lo + hi) // 2
        if keys[mid] < cut:   # AS-OF RULE: a fact of the row's own week is not "before" it
            lo = mid + 1
        else:
            hi = mid
    return lo


class AsOf:
    """The facts as they stood before a row's kickoff. Every accessor goes through `_select`. `memo` is the facts'
    cache (scoped to the Facts object, so a truncated or poisoned copy starts empty); key it by group and by what the
    value depends on, including the as-of point when the value reads the view."""

    def __init__(self, facts: Facts, season: int, week: int, kickoff_utc: str = ""):
        self._facts = facts
        self.season, self.week = int(season), int(week)
        self.kickoff = canon_utc(kickoff_utc) if kickoff_utc else ""
        self._cut = (self.season, self.week)
        self._all: dict = {}

    @property
    def memo(self) -> dict:
        return self._facts.memo

    def _select(self, source, rows, keys):
        lo = _n_before(keys, self._cut)
        out = rows[:lo]
        if self._facts.cls(source) in SAME_WEEK and self.kickoff:
            hi = bisect.bisect_right(keys, self._cut)
            out = out + [r for r in rows[lo:hi] if r.get("utc") and r["utc"] < self.kickoff]
        return out

    def records(self, source: str, by: str | None = None, value=None):
        """The visible records, oldest first: a list, or (without `by`) a tuple cached on the view (no copy per call)."""
        d = self._facts._src.get(source)
        if d is None:
            return [] if by is not None else ()
        if by is None:
            hit = self._all.get(source)
            if hit is None:
                hit = self._all[source] = tuple(self._select(source, *d["all"]))
            return hit
        if by not in d["idx"]:
            raise KeyError(f"{source} is not indexed by {by}")
        hit = d["idx"][by].get(value)
        return self._select(source, *hit) if hit else []

    def latest(self, source, by=None, value=None):
        rs = self.records(source, by, value)
        return rs[-1] if rs else None

    def this_week(self, source, by=None, value=None) -> list:
        return [r for r in self.records(source, by, value) if r["known"] == self._cut]

    def player_games(self, pid, source="player_stats"):
        return self.records(source, "pid", pid)

    def team_games(self, team, source="team_stats"):
        return self.records(source, "team", team)

    def published(self, source, game_id) -> bool:
        """Has `source` published game `game_id`, as this view sees it? Yes when the view holds a record of that game,
        or of a game kicking off after it (the source has caught up past it: a game it lacks then simply has no
        records, as in the history, e.g. an NGS week with no qualifying rusher). No when it holds neither. Live, a
        source published after the stats (snap counts, PFR, expected points, NGS) leaves a played game unpublished
        until its file catches up; offline every source has caught up by the next week. A game with no id or no
        known kickoff, or a source not indexed by game, counts as published (no way to tell)."""
        d = self._facts._src.get(source)
        if game_id is None or (d is not None and "game_id" not in d["idx"]):
            return True
        if d is None:
            return False
        memo = self._facts.memo
        key = ("fs_published", source, game_id, self._cut, self.kickoff)
        hit = memo.get(key)
        if hit is None:
            if self.records(source, "game_id", game_id):
                hit = True
            else:
                ko, last = self._kickoff_of(game_id), self._last_kickoff(source)
                hit = ko is None or (last is not None and last > ko)
            memo[key] = hit
        return hit

    def _kickoff_of(self, game_id):
        g = self.game(game_id)
        return g.get("kickoff_utc") if g else None

    def _last_kickoff(self, source):
        """The latest kickoff among the games of the source's newest visible records (memo per as-of point)."""
        key = ("fs_last_ko", source, self._cut, self.kickoff)
        memo = self._facts.memo
        if key not in memo:
            rows, keys = self._facts._src[source]["all"]
            i = _n_before(keys, self._cut) - 1
            newest = keys[i] if i >= 0 else None
            gids = set()
            while i >= 0 and keys[i] == newest:
                gids.add(rows[i].get("game_id"))
                i -= 1
            kos = [ko for ko in (self._kickoff_of(g) for g in gids if g is not None) if ko]
            memo[key] = max(kos) if kos else None
        return memo[key]

    def report(self, pid, source="injuries"):
        """This week's latest report published before kickoff, or None."""
        rs = self.this_week(source, "pid", pid)
        return rs[-1] if rs else None

    def game(self, game_id, source="schedule"):
        return self.latest(source, "game_id", game_id)


# ---------------------------------------------------------------------------------------------- registry
class Feature:
    __slots__ = ("group", "names", "table", "positions", "sources", "classes", "status_dependent", "na_flag",
                 "usable", "nullable", "fill", "legacy", "fn", "src_hash")

    def applies(self, pos) -> bool:
        return self.positions is None or pos in self.positions


def _src_hash(fn) -> str:
    """The function's source and its module's whole file: a change to a helper the function calls rebuilds."""
    try:
        src = inspect.getsource(fn)
    except (OSError, TypeError):
        src = repr(fn)
    h = hashlib.sha256(src.encode())
    try:
        h.update(Path(inspect.getsourcefile(fn)).read_bytes())
    except (OSError, TypeError):
        h.update(b"<no module file>")
    try:    # a derived cut switched on changes rule-3 inputs with no source change ("" while off: hashes unchanged)
        import derived_out_now
        h.update(derived_out_now.cache_tag().encode())
    except ImportError:
        pass
    return h.hexdigest()[:16]


class Registry:
    def __init__(self):
        self.features: list[Feature] = []
        self.inter: dict = {}       # x_name -> {"formula", "deps", "positions"}
        self.universes: dict = {}   # table -> fn(facts, season) -> [row dicts]
        self.group_meta: dict = {}
        self._names: dict = {}

    def feature(self, group, names, positions=None, sources=(), classes=(), status_dependent=False, table="pw",
                na_flag=False, usable=True, nullable=True, fill="fold_mean", legacy=False):
        """`legacy=True` (the champion-parity group): names keep the champion's own prefixes (`om_`, `nw_`, `def_`)
        and values are stored at full precision; the name rules for banned words still apply."""
        if table not in TABLES:
            raise ValueError(f"{group}: unknown table {table!r}")
        if not NAME_RE.match(group):
            raise ValueError(f"bad group name {group!r}")
        for s in sources:
            if s in BANNED_SOURCES or banned_name(s):
                raise ValueError(f"{group}: banned source {s!r}")
        for c in classes:
            if c not in CLASSES:
                raise ValueError(f"{group}: unknown class {c!r}")
        names = [names] if isinstance(names, str) else list(names)
        for n in names:
            if not NAME_RE.match(n) or n.endswith("__na"):
                raise ValueError(f"bad feature name {n!r}")
            if banned_name(n):
                raise ValueError(f"{n}: a banned name (ranks, Sleeper, projections)")
            if legacy:
                if n.startswith(RESERVED) or "__" in n:
                    raise ValueError(f"{n}: a legacy name may not start with {RESERVED} (they route the join)")
            elif n.split("_")[0] not in ENTITY[table]:
                raise ValueError(f"{n}: entity prefix must be one of {ENTITY[table]} on table {table}")
            if n in self._names:
                raise ValueError(f"{n}: registered twice ({self._names[n]} and {group})")

        def deco(fn):
            f = Feature()
            f.group, f.names, f.table, f.fn = group, names, table, fn
            f.positions = None if positions in (None, "all") else frozenset(positions)
            f.sources, f.classes = tuple(sources), tuple(classes)
            f.status_dependent, f.na_flag, f.usable, f.nullable, f.fill = (
                bool(status_dependent), bool(na_flag), bool(usable), bool(nullable), fill)
            f.legacy = bool(legacy)
            f.src_hash = _src_hash(fn)
            for n in names:
                self._names[n] = group
            self.features.append(f)
            return fn
        return deco

    def interaction(self, name, formula, positions=None):
        if not name.startswith("x_") or not NAME_RE.match(name) or banned_name(name):
            raise ValueError(f"bad interaction name {name!r}")
        if name in self.inter:
            raise ValueError(f"{name}: registered twice")
        deps = sorted(_formula_names(formula))
        self.inter[name] = {"formula": formula, "deps": deps,
                            "positions": None if positions in (None, "all") else sorted(positions)}

    def universe(self, table):
        def deco(fn):
            self.universes[table] = fn
            return fn
        return deco

    def describe_group(self, group, **meta):
        self.group_meta[group] = meta

    # -- queries
    def groups(self):
        return sorted({f.group for f in self.features})

    def by(self, group=None, table=None):
        return [f for f in self.features if (group is None or f.group == group) and (table is None or f.table == table)]

    def group_hash(self, group) -> str:
        h = hashlib.sha256(f"v{STORE_VERSION}".encode())
        for f in sorted(self.by(group), key=lambda f: f.names[0]):
            h.update(json.dumps([f.names, f.table, sorted(f.positions or []), f.sources, f.classes, f.status_dependent,
                                 f.na_flag, f.usable, f.nullable, f.fill, f.legacy, f.src_hash]).encode())
        return h.hexdigest()[:16]

    def rows(self, facts, season) -> dict:
        """The universe: {table: [row dicts]}."""
        out = default_universe(facts, season)
        for t, fn in self.universes.items():
            out[t] = list(fn(facts, season))
        return out


REGISTRY = Registry()
feature = REGISTRY.feature
interaction = REGISTRY.interaction
universe = REGISTRY.universe
describe_group = REGISTRY.describe_group


def default_universe(facts: Facts, season: int) -> dict:
    """tw and gm rows from the `schedule` source; pw is registered by a group module."""
    gm, tw = [], []
    for g in facts.rows("schedule"):
        if g.get("season", g["known"][0]) != season:
            continue
        s, w = season, int(g.get("week", g["known"][1]))
        gm.append({"game_id": g["game_id"], "season": s, "week": w, "home_team": g["home"], "away_team": g["away"],
                   "kickoff_utc": g["kickoff_utc"]})
        for team, opp, home in ((g["home"], g["away"], 1), (g["away"], g["home"], 0)):
            tw.append({"season": s, "week": w, "team": team, "opp": opp, "game_id": g["game_id"], "home": home,
                       "kickoff_utc": g["kickoff_utc"]})
    return {"pw": [], "tw": tw, "gm": gm}


def _group_files(path: Path) -> list:
    out = []
    for p in sorted(path.glob("*.py")):
        if p.name.startswith("_"):
            continue
        src = p.read_text()
        bad = [b for b in BANNED_IMPORTS if b in src]
        if bad:
            raise ImportError(f"{p.name} uses {', '.join(bad)}: ranks, labels and benchmarks never reach a feature")
        out.append(p)
    return out


def _exec_module(name, p):
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def discover(registry: Registry | None = None, path: Path | None = None) -> list[str]:
    """Import every scripts/fsg/*.py into the global REGISTRY (no shared list to edit). A module that imports a
    banned reader is refused."""
    path = Path(path or FSG_DIR)
    loaded = []
    for p in _group_files(path):
        name = "fsg_" + p.stem
        if name not in sys.modules:
            _exec_module(name, p)
        loaded.append(p.stem)
    return loaded


_GROUP_GLOBALS = ("REGISTRY", "feature", "interaction", "universe", "describe_group")
_FRESH = [0]


def _in_dir(mod, path: Path) -> bool:
    f = getattr(mod, "__file__", None)
    try:
        return bool(f) and Path(f).resolve().parent == path
    except (OSError, ValueError):
        return False


def fresh_registry(fsg_dir=None) -> Registry:
    """A new Registry from freshly executed group modules: module-level state (a cache a feature filled from an
    earlier run) starts empty. Every module loaded from the directory (helpers included) is set aside while the
    group modules run and put back after, so the global REGISTRY and `discover`'s modules are untouched. T1 and T2
    run each side of the comparison on one of these."""
    path = Path(fsg_dir or FSG_DIR).resolve()
    reg = Registry()
    g = globals()
    saved = {k: g[k] for k in _GROUP_GLOBALS}
    old = {n: m for n, m in list(sys.modules.items()) if _in_dir(m, path)}
    for n in old:
        del sys.modules[n]
    _FRESH[0] += 1
    g.update(REGISTRY=reg, feature=reg.feature, interaction=reg.interaction, universe=reg.universe,
             describe_group=reg.describe_group)
    try:
        for p in _group_files(path):
            _exec_module(f"fsgfresh{_FRESH[0]}_{p.stem}", p)
    finally:
        g.update(saved)
        for n, m in list(sys.modules.items()):
            if _in_dir(m, path):
                del sys.modules[n]
        sys.modules.update(old)
    return reg


# ---------------------------------------------------------------------------------------------- formulas
_OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b}
_FUNCS = {"min": min, "max": max, "abs": abs}


def _formula_names(formula: str) -> set:
    tree = ast.parse(formula, mode="eval")
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.USub, ast.Load) + tuple(_OPS)):
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
            continue
        if isinstance(node, ast.Name):
            if node.id not in _FUNCS:
                names.add(node.id)
            continue
        raise ValueError(f"formula {formula!r}: {type(node).__name__} is not allowed")
    return names


def compile_formula(formula: str):
    """A function of {name: value} for an x_* formula, compiled once (a null input or a division by zero gives null)."""
    hit = _COMPILED.get(formula)
    if hit is not None:
        return hit
    _formula_names(formula)   # refuses anything but numbers, names, + - * /, min, max, abs

    def build(n):
        if isinstance(n, ast.Expression):
            return build(n.body)
        if isinstance(n, ast.Constant):
            c = n.value
            return lambda v: c
        if isinstance(n, ast.Name):
            k = n.id
            return lambda v: v.get(k)
        if isinstance(n, ast.UnaryOp):
            f = build(n.operand)

            def neg(v):
                x = f(v)
                return None if x is None else -x
            return neg
        if isinstance(n, ast.BinOp):
            fa, fb, op, div = build(n.left), build(n.right), _OPS[type(n.op)], isinstance(n.op, ast.Div)

            def binop(v):
                x, y = fa(v), fb(v)
                if x is None or y is None or (div and y == 0):
                    return None
                return op(x, y)
            return binop
        if isinstance(n, ast.Call):
            fs, fn = [build(x) for x in n.args], _FUNCS[n.func.id]

            def call(v):
                args = [f(v) for f in fs]
                return None if any(x is None for x in args) else fn(*args)
            return call
        raise ValueError(type(n).__name__)
    out = _COMPILED[formula] = build(ast.parse(formula, mode="eval"))
    return out


_COMPILED: dict = {}


def eval_formula(formula: str, values: dict):
    return compile_formula(formula)(values)


# ---------------------------------------------------------------------------------------------- compute
def _clean(v, name, legacy=False):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError(f"{name}: {v} (no NaN or infinity in the store; use null)")
        return v if legacy else float(f"{v:.5g}")
    raise ValueError(f"{name}: {type(v).__name__} is not a number")


def _keyfn(table):
    ks = KEYS[table]
    return lambda r: tuple(r[k] for k in ks)


def compute(facts: Facts, feats: list, rows: list, table: str) -> dict:
    """{name: [values in row order]} for the given features on the given rows."""
    cols = {n: [] for f in feats for n in f.names}
    views = {}
    for row in rows:
        vk = (row["season"], row["week"], row.get("kickoff_utc", ""))
        view = views.get(vk)
        if view is None:
            view = views[vk] = AsOf(facts, *vk)
        for f in feats:
            if table == "pw" and not f.applies(row.get("pos")):
                out = {}
            else:
                out = f.fn(view, row) or {}
                extra = set(out) - set(f.names)
                if extra:
                    raise ValueError(f"{f.group}: returned unregistered {sorted(extra)}")
            for n in f.names:
                cols[n].append(_clean(out.get(n), n, f.legacy))
    return cols


def _keyline(table, rows):
    return {k: [r.get(k) for r in rows] for k in KEYS[table] + tuple(c for c in IDS[table] if c not in KEYS[table])}


def _coverage(table, keys, cols):
    pos = keys.get("pos") if table == "pw" else None
    cov = {}
    for n, vals in cols.items():
        tot, nn = {}, {}
        for i, v in enumerate(vals):
            p = pos[i] if pos else "all"
            tot[p] = tot.get(p, 0) + 1
            nn[p] = nn.get(p, 0) + (v is not None)
        cov[n] = {p: round(nn[p] / tot[p], 4) for p in sorted(tot, key=str)}
    return cov


# ---------------------------------------------------------------------------------------------- storage
def part_path(root, table, season, group=None) -> Path:
    return Path(root) / (f"{table}_{season}__{group}.jsonl.gz" if group else f"{table}_{season}.jsonl.gz")


def _dumps(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False)


def write_table(path, header: dict, keys: dict, cols: dict):
    """Columnar JSON lines, gzip: header, key columns, then one line a column (sorted). Atomic, byte-stable."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write((_dumps(header) + "\n").encode())
        gz.write((_dumps(keys) + "\n").encode())
        for n in sorted(cols):
            gz.write((_dumps([n, cols[n]]) + "\n").encode())
    os.replace(tmp, path)


def _no_const(c):
    raise ValueError(f"{c} in the store")


def read_header(path):
    with gzip.open(path, "rt") as f:
        return json.loads(f.readline())


def read_part(path, cols=None, accept=None):
    """(header, keys, {col: values}); only the lines of the asked-for columns are parsed. `accept(header)` false:
    (header, None, None) without reading further."""
    want = None if cols is None else set(cols)
    out = {}
    with gzip.open(path, "rt") as f:
        header = json.loads(f.readline())
        if accept is not None and not accept(header):
            return header, None, None
        keys = json.loads(f.readline())
        for line in f:
            name = line[2:line.index('"', 2)]
            if want is None or name in want:
                out[name] = json.loads(line, parse_constant=_no_const)[1]
    return header, keys, out


def parts(root, table, season) -> list[Path]:
    root = Path(root)
    one = part_path(root, table, season)
    return ([one] if one.exists() else []) + sorted(root.glob(f"{table}_{season}__*.jsonl.gz"))


def _part_group(path: Path):
    """(table, group) from a part's file name, or None for an ungrouped file (labels, benchmarks)."""
    stem = path.name[:-len(".jsonl.gz")]
    head, sep, group = stem.partition("__")
    return (head.split("_")[0], group) if sep else None


def read_table(table, season, cols=None, root=None, manifest=None):
    """(ids: {key or id col: list}, {col: list}) for one table-season, the group parts merged by key. A group part
    is read only when its group is in the manifest with the same hash: a renamed, removed or stale group's old file
    is never read. Ungrouped files (labels, benchmarks) are read as they are."""
    root = Path(root or STORE)
    ps = parts(root, table, season)
    if not ps:
        return {}, {}
    groups = None
    if any(_part_group(p) for p in ps):
        man = manifest
        if man is None:
            try:
                man = load_manifest(root)
            except (OSError, ValueError) as e:
                raise ValueError(f"{root}: no readable manifest.json ({e}); run build") from None
        groups = {g: m.get("hash") for g, m in man.get("groups", {}).items()}

    def accept(h):
        g = h.get("group")
        return g is None or (g in groups and h.get("registry_hash") == groups[g])
    kcols = KEYS[table]
    base_ids, data, order = None, {}, None
    for p in ps:
        _, keys, got = read_part(p, cols, accept)
        if keys is None:
            continue
        ktup = list(zip(*(keys[k] for k in kcols)))
        if base_ids is None:
            base_ids, order = keys, ktup
            data.update(got)
            continue
        if ktup == order:
            data.update(got)
        else:
            pos = {k: i for i, k in enumerate(ktup)}
            for n, vals in got.items():
                data[n] = [vals[pos[k]] if k in pos else None for k in order]
    return (base_ids or {}), data


def read_labels(seasons, cols=None, root=None):
    """Labels (`lb`), for the fit's target only: never joined into a feature matrix."""
    return {s: read_table("lb", s, cols, root) for s in seasons}


def read_benchmarks(seasons, cols=None, root=None):
    """Benchmarks (`bm`): the champion's walk-forward number, Sleeper's projection. Scoring only, never an input."""
    return {s: read_table("bm", s, cols, root) for s in seasons}


# ---------------------------------------------------------------------------------------------- build
def _fresh(path, ghash, through, keys) -> bool:
    if not path.exists():
        return False
    try:
        with gzip.open(path, "rt") as f:
            h = json.loads(f.readline())
            k = json.loads(f.readline())
    except (OSError, ValueError, EOFError):
        return False
    return h.get("registry_hash") == ghash and h.get("facts_through") == through and k == keys


def build(facts: Facts, seasons, groups=None, registry: Registry | None = None, universe_fn=None, root=None,
          on_file=None, log=None) -> dict:
    """Write every (table, season, group) part that is not fresh, then the manifest. Returns {"written", "skipped"}."""
    reg = registry or REGISTRY
    root = Path(root or STORE)
    groups = sorted(groups or reg.groups())
    unknown = set(groups) - set(reg.groups())
    if unknown:
        raise ValueError(f"unknown groups: {sorted(unknown)}")
    done = {"written": [], "skipped": [], "removed": []}
    if root.exists():   # parts of groups (or group-tables) no longer registered: never read, now removed
        for p in sorted(root.glob("*__*.jsonl.gz")):
            tg = _part_group(p)
            if tg and not reg.by(tg[1], tg[0]):
                p.unlink()
                done["removed"].append(p.name)
    for season in seasons:
        U = universe_fn(facts, season) if universe_fn else reg.rows(facts, season)
        through = facts.through(season)
        for table in TABLES:
            rows = sorted(U.get(table, []), key=_keyfn(table))
            keys = _keyline(table, rows)
            for g in groups:
                feats = reg.by(g, table)
                if not feats:
                    continue
                path = part_path(root, table, season, g)
                ghash = reg.group_hash(g)
                if _fresh(path, ghash, through, keys):
                    done["skipped"].append(path.name)
                    continue
                cols = compute(facts, feats, rows, table)
                header = {"v": STORE_VERSION, "table": table, "season": season, "group": g, "registry_hash": ghash,
                          "built": through, "n": len(rows), "facts_through": through,
                          "cov": _coverage(table, keys, cols)}
                write_table(path, header, keys, cols)
                done["written"].append(path.name)
                if log:
                    log(f"wrote {path.name} ({len(rows)} rows, {len(cols)} columns)")
                if on_file:
                    on_file(path)
    write_manifest(reg, root)
    return done


def manifest_dict(reg: Registry, root) -> dict:
    root = Path(root)
    heads = {}
    for p in sorted(root.glob("*__*.jsonl.gz")):
        try:
            h = read_header(p)
        except (OSError, ValueError, EOFError):
            continue
        heads.setdefault((h["group"], h["table"]), []).append(h)
    feats = {}
    for f in reg.features:
        hs = sorted(heads.get((f.group, f.table), []), key=lambda h: h["season"])
        fresh = [h for h in hs if h["registry_hash"] == reg.group_hash(f.group)]
        for n in f.names:
            cov = {str(h["season"]): h["cov"].get(n, {}) for h in fresh}
            first = next((int(s) for s, c in sorted(cov.items()) if any(v > 0 for v in c.values())), None)
            feats[n] = {"group": f.group, "table": f.table, "positions": sorted(f.positions) if f.positions else "all",
                        "sources": list(f.sources), "classes": list(f.classes), "status_dependent": f.status_dependent,
                        "na_flag": f.na_flag, "usable": f.usable, "nullable": f.nullable, "fill": f.fill,
                        "legacy": f.legacy,
                        "hash": f.src_hash, "first_season": first, "coverage": cov}
    for n, x in reg.inter.items():
        metas = []
        for d in x["deps"]:
            try:
                metas.append(feats[_resolve(d, feats)[0]])
            except ValueError as e:
                raise ValueError(f"{n}: formula reads {d}: {e}") from None
        pos = x["positions"]
        if pos is None:
            sets = [set(m["positions"]) for m in metas if m["positions"] != "all"]
            pos = sorted(set.intersection(*sets)) if sets else "all"
        feats[n] = {"group": "x", "table": "x", "formula": x["formula"], "deps": x["deps"], "positions": pos,
                    "usable": all(m["usable"] for m in metas), "na_flag": False, "nullable": True,
                    "fill": "fold_mean"}
    return {"v": STORE_VERSION, "groups": {g: {"hash": reg.group_hash(g), **reg.group_meta.get(g, {})}
                                           for g in reg.groups()},
            "features": feats}


def write_manifest(reg: Registry, root) -> Path:
    path = Path(root) / "manifest.json"
    text = json.dumps(manifest_dict(reg, root), indent=1, sort_keys=True) + "\n"
    if not path.exists() or path.read_text() != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name("manifest.json.tmp")
        tmp.write_text(text)
        os.replace(tmp, path)
    return path


def load_manifest(root=None) -> dict:
    return json.loads((Path(root or STORE) / "manifest.json").read_text())


# ---------------------------------------------------------------------------------------------- matrix
def _resolve(c, F) -> tuple:
    """(manifest name, table, join) for a column a matrix or formula asks for, by the design's joins: a pw column
    as it is; `t_*` (tw) through pw.team; `o_*` is the opponent's `d_*` through pw.opp; `g_*` (gm) through
    pw.game_id. A tw `d_*` asked for directly is refused (it joins only as the opponent's `o_*`)."""
    meta = F.get(c)
    if meta is not None and meta.get("table") in TABLES:
        t = meta["table"]
        if t == "tw":
            if not c.startswith("t_"):
                raise ValueError(f"{c}: a defense column joins to a player's row only as the opponent's o_{c[2:]}")
            return c, "tw", "team"
        return c, t, ("game_id" if t == "gm" else None)
    if c.startswith("o_"):
        d = F.get("d_" + c[2:])
        if d is not None and d.get("table") == "tw":
            return "d_" + c[2:], "tw", "opp"
    raise ValueError(f"{c}: not a feature in the manifest (labels and benchmarks are never inputs)")


def matrix(pos, seasons, cols, impute="none", train=None, fill=None, root=None, manifest=None) -> dict:
    """One position's feature matrix: pw rows of that position joined to their team's t_*, the opponent's d_* (as o_*)
    and the game's g_*, plus x_* formulas. Refuses unknown, unusable, label, not-applicable and unbuilt columns.
    impute: "none" (nulls stay) or "fold_mean" (mean of the `train` rows; an exported `fill` must cover every column
    unless `train` is given; adds `<name>__na` where the manifest says na_flag).
    Returns {"ids": {...}, "cols": [names], "X": {name: list}, "fill": {...}}."""
    root = Path(root or STORE)
    man = manifest or load_manifest(root)
    F = man["features"]
    need, meta_of = {}, {}

    def want(c):
        if c.startswith(("y_", "bm_")):
            raise ValueError(f"{c}: labels and benchmarks are never inputs")
        if c.startswith("x_"):
            if c not in F:
                raise ValueError(f"{c}: not a feature in the manifest")
            meta = F[c]
        else:
            stored, t, join = _resolve(c, F)
            meta = F[stored]
            need[c] = (stored, t, join)
        if not meta.get("usable", False):
            raise ValueError(f"{c}: marked unusable (an oracle column or a label)")
        if meta["positions"] != "all" and pos not in meta["positions"]:
            raise ValueError(f"{c}: not applicable to {pos}")
        meta_of[c] = meta
        return meta
    for c in cols:
        meta = want(c)
        if c.startswith("x_"):
            for d in meta["deps"]:
                if d not in meta_of:
                    want(d)
    by_table = {t: sorted({st for st, tt, _ in need.values() if tt == t}) for t in TABLES}
    ids_out = {k: [] for k in KEYS["pw"] + IDS["pw"]}
    raw = {c: [] for c in need}
    for s in seasons:
        ids, pw = read_table("pw", s, by_table["pw"], root, man)
        if not ids:
            continue
        sel = [i for i, p in enumerate(ids["pos"]) if p == pos]
        for k in ids_out:
            col = ids.get(k)
            ids_out[k].extend([col[i] for i in sel] if col is not None else [None] * len(sel))
        side = {}
        for t in ("tw", "gm"):
            if by_table[t]:
                side[t] = read_table(t, s, by_table[t], root, man)
        jidx = {}
        if "tw" in side:
            tw_i = {k: i for i, k in enumerate(zip(*(side["tw"][0].get(k, []) for k in KEYS["tw"])))}
            for join in {j for _, t, j in need.values() if t == "tw"}:
                se, wk, jc = ids["season"], ids["week"], ids[join]
                jidx[join] = [tw_i.get((se[i], wk[i], jc[i])) for i in sel]
        if "gm" in side:
            gm_i = {k: i for i, k in enumerate(side["gm"][0].get("game_id", []))}
            jidx["game_id"] = [gm_i.get(ids["game_id"][i]) for i in sel]
        for c, (stored, t, join) in need.items():
            col = (pw if t == "pw" else side[t][1]).get(stored)
            if col is None:
                raise ValueError(f"{c}: no current {t} part holds {stored} for {s} (stale or not built: run build)")
            if t == "pw":
                raw[c].extend([col[i] for i in sel])
            else:
                raw[c].extend([None if j is None else col[j] for j in jidx[join]])
    n = len(ids_out["pid"])
    X = {}
    for c in cols:
        if c.startswith("x_"):
            fn, deps = compile_formula(F[c]["formula"]), F[c]["deps"]
            X[c] = [fn({d: raw[d][i] for d in deps}) for i in range(n)]
        else:
            X[c] = list(raw[c])
    out_cols, fills = list(cols), {}
    if impute == "fold_mean":
        if fill is None and train is None:
            raise ValueError("fold_mean needs `train` (which rows are the fold's training rows) or an exported `fill`")
        if train is None:
            missing = [c for c in cols if c not in fill]
            if missing:
                raise ValueError(f"fold_mean: the exported fill lacks {missing} and no `train` says which rows to use")
        mask = None if train is None else [bool(train({k: ids_out[k][i] for k in ids_out})) for i in range(n)]
        for c in cols:
            if fill is not None and c in fill:
                m = fill[c]
            else:
                tv = [v for v, ok in zip(X[c], mask) if v is not None and ok]
                m = sum(tv) / len(tv) if tv else 0.0
            fills[c] = m
            if meta_of[c].get("na_flag"):
                X[c + "__na"] = [int(v is None) for v in X[c]]
                out_cols.append(c + "__na")
            X[c] = [m if v is None else v for v in X[c]]
    elif impute != "none":
        raise ValueError(f"unknown impute {impute!r}")
    return {"ids": ids_out, "cols": out_cols, "X": X, "fill": fills}


# ---------------------------------------------------------------------------------------------- checks (T1, T2, T5, T8)
def _rows_by_week(reg, facts, season, universe_fn):
    U = universe_fn(facts, season) if universe_fn else reg.rows(facts, season)
    return {t: sorted(U.get(t, []), key=_keyfn(t)) for t in TABLES}


def _ko(row):
    k = row.get("kickoff_utc")
    return canon_utc(k) if k else ""


def _check(facts, side, registry, fresh, seasons, weeks, groups, universe_fn) -> dict:
    """Stored values (one full-season compute, as `build` does it, on fresh group modules and an empty memo)
    against each kickoff slot's rows recomputed from `side(facts, season, week, kickoff)` on fresh group modules."""
    if fresh is None:
        fresh = (lambda: registry) if registry is not None else fresh_registry
    bad = {}
    for s in seasons:
        r0 = fresh()
        gs = set(groups or r0.groups())
        R = _rows_by_week(r0, facts, s, universe_fn)
        base = facts.fork()
        clean = {}
        for t in TABLES:
            feats = [f for f in r0.by(table=t) if f.group in gs]
            if R[t] and feats:
                clean[t] = compute(base, feats, R[t], t)
        slots = sorted({(r["week"], _ko(r)) for t in clean for r in R[t]})
        for w, ko in slots:
            if weeks and w not in weeks:
                continue
            alt = side(facts, s, w, ko)
            r1 = fresh()
            for t in clean:
                idx = [i for i, r in enumerate(R[t]) if r["week"] == w and _ko(r) == ko]
                feats = [f for f in r1.by(table=t) if f.group in gs]
                if not idx or not feats:
                    continue
                got = compute(alt, feats, [R[t][i] for i in idx], t)
                _diff({n: [clean[t][n][i] for i in idx] for n in got}, got, bad)
    return bad


def _diff(a, b, into):
    for n in a:
        d = sum(1 for x, y in zip(a[n], b[n]) if x != y)
        if d:
            into[n] = into.get(n, 0) + d


def truncation_check(facts, registry=None, seasons=None, weeks=None, groups=None, universe_fn=None,
                     fresh=None) -> dict:
    """T1: {column: rows that changed} when each kickoff slot's rows are rebuilt from facts holding only what that
    slot may see (week > w removed; the week's post-game classes and its pre-game records not dated before kickoff
    removed). Empty = no leak. Each side runs on its own registry: `fresh()` if given; else, with no `registry`,
    freshly executed scripts/fsg modules (`fresh_registry`), so a module-level cache can't carry the clean run's
    values into the truncated one; else the given registry as it is (memo still per side)."""
    return _check(facts, lambda f, s, w, ko: f.truncated(s, w, ko), registry, fresh, seasons, weeks, groups,
                  universe_fn)


def poison_check(facts, registry=None, seasons=None, weeks=None, groups=None, universe_fn=None,
                 status_field="status", fresh=None) -> dict:
    """T2: {column: rows that changed} when every record a slot may not see is poisoned (numbers 1e6, statuses
    flipped, text altered). Registries as in `truncation_check`."""
    return _check(facts, lambda f, s, w, ko: f.poisoned(s, w, ko, status_field), registry, fresh, seasons, weeks,
                  groups, universe_fn)


def audit(registry=None, fsg_dir=None, extra_banned=()) -> list[str]:
    """T5: banned names (own_model's rank and Sleeper fields, the banned words), banned sources, banned imports."""
    reg = registry or REGISTRY
    banned = set(extra_banned)
    try:
        if str(Path(__file__).resolve().parent) not in sys.path:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
        import own_model as OM
        banned |= set(OM.RANK_FIELDS) | set(OM.SLEEPER_FIELDS)
    except Exception as e:  # noqa: BLE001  (own_model unavailable: the word rules still apply)
        print(f"audit: own_model not importable ({e}); word rules only", file=sys.stderr)
    out = []
    names = [n for f in reg.features for n in f.names] + list(reg.inter)
    for n in names:
        if n in banned or n.split("_", 1)[-1] in banned or banned_name(n):   # with or without the entity prefix
            out.append(f"banned name {n}")
    for f in reg.features:
        for s in f.sources:
            if s in BANNED_SOURCES or banned_name(s):
                out.append(f"{f.group}: banned source {s}")
    d = Path(fsg_dir or FSG_DIR)
    for p in sorted(d.glob("*.py")) if d.exists() else []:
        src = p.read_text()
        for b in BANNED_IMPORTS:
            if b in src:
                out.append(f"{p.name}: uses {b}")
        for m in BANNED_READ_RE.finditer(src):
            out.append(f"{p.name}: reads labels or benchmarks ({m.group(0)})")
    return out


def validate(root=None, registry=None) -> list[str]:
    """T8: every stored column is in the manifest and the reverse; no NaN/infinity; nulls only where allowed;
    each file's registry hash matches the registry."""
    reg = registry or REGISTRY
    root = Path(root or STORE)
    out = []
    try:
        F = load_manifest(root)["features"]
    except (OSError, ValueError) as e:
        return [f"manifest unreadable: {e}"]
    reg_names = {n for f in reg.features for n in f.names} | set(reg.inter)
    for n in sorted(set(F) ^ reg_names):
        out.append(f"manifest and registry differ on {n}")
    for p in sorted(root.glob("*__*.jsonl.gz")):
        try:
            h, keys, cols = read_part(p)
        except ValueError as e:
            out.append(f"{p.name}: {e}")
            continue
        if h.get("registry_hash") != reg.group_hash(h.get("group")):
            out.append(f"{p.name}: registry hash {h.get('registry_hash')} is stale")
        expect = {n for f in reg.by(h.get("group"), h.get("table")) for n in f.names}
        for n in sorted(set(cols) - expect):
            out.append(f"{p.name}: column {n} is not in the manifest for this group")
        for n in sorted(expect - set(cols)):
            out.append(f"{p.name}: manifest column {n} is missing")
        for n, vals in cols.items():
            meta = F.get(n)
            if meta is None:
                continue
            if len(vals) != h.get("n"):
                out.append(f"{p.name}: {n} has {len(vals)} values for {h.get('n')} rows")
            for i, v in enumerate(vals):
                if v is None:
                    applicable = meta["positions"] == "all" or h["table"] != "pw" or keys["pos"][i] in meta["positions"]
                    if not meta.get("nullable", True) and applicable:
                        out.append(f"{p.name}: {n} is null where the manifest says never")
                        break
                elif isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                    out.append(f"{p.name}: {n} holds {v!r}")
                    break
    return out


# ---------------------------------------------------------------------------------------------- CLI
def _seasons(text):
    a, _, b = text.partition("-")
    return list(range(int(a), int(b or a) + 1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("seasons")
    b.add_argument("--groups", default="")
    b.add_argument("--root", default=str(STORE))
    for c in ("manifest", "validate"):
        sub.add_parser(c).add_argument("--root", default=str(STORE))
    a = ap.parse_args(argv)
    discover()
    if a.cmd == "build":
        try:
            import fs_build
        except ImportError:
            sys.exit("the complete facts loader (scripts/fs_build.py) is missing")
        seasons = _seasons(a.seasons)
        facts = fs_build.load(seasons, log=print)
        res = fs_build.build(facts, seasons, [g for g in a.groups.split(",") if g] or None, root=a.root, log=print)
        print(f"{len(res['written'])} written, {len(res['skipped'])} fresh and skipped")
    elif a.cmd == "manifest":
        print(write_manifest(REGISTRY, a.root))
    else:
        probs = validate(a.root)
        print("\n".join(probs) or "ok")
        return 1 if probs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
