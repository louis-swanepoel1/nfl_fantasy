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
    Facts().add(source, cls, rows)               dated records; rows carry known=(season, week) [+ utc]
    @feature(group, names, positions, sources, classes, ...)   register a feature function (scripts/fsg/*.py)
    interaction("x_name", "a * b")                an x_* formula, computed after the join
    @universe("pw")                               the rows a table has for a season (tw/gm default from schedule)
    AsOf(facts, season, week, kickoff_utc)        records / player_games / team_games / latest / this_week / report / game
    build(facts, seasons, groups=None, ...)       write .cache/fstore/{table}_{season}__{group}.jsonl.gz + manifest.json
    read_table(table, season, cols=None)          (ids, {col: values}); only the asked-for columns are parsed
    matrix(pos, seasons, cols, impute="none"|"fold_mean", train=None, fill=None)
    truncation_check / poison_check / audit / validate     tests T1, T2, T5, T8 as functions (job 10 reuses them)

Decisions (where the design left a choice; the simplest reading, recorded here and in the status report):
 1. `known` is the (season, week) the fact belongs to. A fact is visible to a row of (season, week) when its
    week is strictly earlier (the as-of rule, `_n_before`). A record of the row's own week is visible only when
    its source's class is pre-game (`pregame`, `report`, `snapshot`, `static`) and it carries `utc` strictly
    before the row's kickoff. Lagged classes (`lag1`, `ftn`, `season_after`) are lagged by the facts loader
    setting `known` later (e.g. FTN of a Thursday game: known = week + 1; participation: (season, 99)).
 2. One file per (table, season, group): `{table}_{season}__{group}.jsonl.gz`. That is what makes the build
    resumable per (season, group) and lets group jobs build in parallel. `read_table` merges the parts by key.
    Labels and benchmarks (written by the facts job) use `{table}_{season}.jsonl.gz`, which `read_table` reads too.
 3. A part is fresh (skipped) when its header's `registry_hash` (the group's hash: store version, every
    feature's metadata and function source) and `facts_through` match and its key line equals the universe's.
 4. `built` in the header is the facts stamp, not the wall clock, and gzip's mtime is 0, so an interrupted and
    restarted build writes byte-identical files. Writes are atomic (temp file, then rename).
 5. The header adds `group` and `cov` (non-null share per position) to the design's fields, so the manifest's
    coverage is assembled from headers without re-reading columns.
 6. Line 2 holds the key columns and the table's other id columns.
 7. A pw column not applicable to a row's position is stored as null there; `matrix` refuses it for that position.
 8. `x_*` formulas are arithmetic strings over column names (+ - * /, min, max, abs), kept in the manifest as
    data; a null input or a division by zero gives null.
 9. `fold_mean` needs `train` (a predicate on the row's ids) or a `fill` from an export; the fill is the mean of
    the training rows only, 0.0 when a column has no training value. `__na` indicators come with `fold_mean`.
10. Banned names are matched as substrings (`ecr`, `rank`, `dyn`, `adp`, `sleeper`, `proj`), as the design's
    T5 says: a depth-chart order has to be named e.g. `a_depth_ord`.
11. The default tw/gm universe reads the facts source `schedule` (fields game_id, home, away, kickoff_utc);
    pw has no default: a group module registers it with `@universe("pw")` (the champion-parity job).
12. The CLI loads facts with `fs_facts.load(seasons) -> Facts` (the facts job provides it, history seasons included).
Standard library only."""
from __future__ import annotations

import argparse
import ast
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
BANNED_WORDS = ("ecr", "rank", "dyn", "adp", "sleeper", "proj")
BANNED_SOURCES = frozenset({"lb", "bm", "labels", "benchmarks"})
BANNED_IMPORTS = ("ecr_hist", "read_labels", "read_benchmarks")
POISON = 1e6
_FACT_FIELDS = frozenset({"known", "utc", "season", "week"})


def banned_name(name: str) -> bool:
    return any(w in name for w in BANNED_WORDS)


# ---------------------------------------------------------------------------------------------- facts
class Facts:
    """Dated records per source. `add` copies and sorts; the indexes serve the view's accessors."""
    INDEX = ("pid", "team", "game_id")

    def __init__(self, stamps: dict | None = None):
        self._src: dict = {}
        self.stamps = dict(stamps or {})   # {season: str}: what the loader read, for the resume check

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
        return json.dumps({str(s): v for s, v in sorted(self.stamps.items()) if int(s) <= season}, sort_keys=True)

    def _derive(self, fn):
        out = Facts(self.stamps)
        for s, d in self._src.items():
            rows = [x for x in (fn(d["cls"], r) for r in d["all"][0]) if x is not None]
            out.add(s, d["cls"], rows, d["index"])
        return out

    def truncated(self, season: int, week: int) -> "Facts":
        """T1: every record of week >= w removed, pre-game classes of week w kept."""
        cut = (season, week)

        def keep(cls, r):
            if r["known"] < cut or (r["known"] == cut and cls in SAME_WEEK):
                return r
            return None
        return self._derive(keep)

    def poisoned(self, season: int, week: int, kickoff: str, status_field="status") -> "Facts":
        """T2: every number of a record a row at (season, week, kickoff) must not see becomes 1e6; its status flips."""
        cut = (season, week)

        def bad(cls, r):
            if r["known"] > cut:
                return True
            if r["known"] < cut:
                return False
            return not (cls in SAME_WEEK and r.get("utc") and r["utc"] < kickoff)

        def poison(cls, r):
            if not bad(cls, r):
                return r
            r = dict(r)
            for k, v in r.items():
                if k not in _FACT_FIELDS and isinstance(v, (int, float)) and not isinstance(v, bool):
                    r[k] = POISON
            if isinstance(r.get(status_field), str):
                r[status_field] = "Active" if r[status_field] == "Out" else "Out"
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
    """The facts as they stood before a row's kickoff. Every accessor goes through `_select`."""

    def __init__(self, facts: Facts, season: int, week: int, kickoff_utc: str = ""):
        self._facts = facts
        self.season, self.week, self.kickoff = int(season), int(week), kickoff_utc or ""
        self._cut = (self.season, self.week)

    def _select(self, source, rows, keys):
        lo = _n_before(keys, self._cut)
        out = rows[:lo]
        if self._facts.cls(source) in SAME_WEEK and self.kickoff:
            hi = bisect.bisect_right(keys, self._cut)
            out = out + [r for r in rows[lo:hi] if r.get("utc") and r["utc"] < self.kickoff]
        return out

    def records(self, source: str, by: str | None = None, value=None) -> list:
        d = self._facts._src.get(source)
        if d is None:
            return []
        if by is None:
            return self._select(source, *d["all"])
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

    def report(self, pid, source="injuries"):
        """This week's latest report published before kickoff, or None."""
        rs = self.this_week(source, "pid", pid)
        return rs[-1] if rs else None

    def game(self, game_id, source="schedule"):
        return self.latest(source, "game_id", game_id)


# ---------------------------------------------------------------------------------------------- registry
class Feature:
    __slots__ = ("group", "names", "table", "positions", "sources", "classes", "status_dependent", "na_flag",
                 "usable", "nullable", "fill", "fn", "src_hash")

    def applies(self, pos) -> bool:
        return self.positions is None or pos in self.positions


def _src_hash(fn) -> str:
    try:
        src = inspect.getsource(fn)
    except (OSError, TypeError):
        src = repr(fn)
    return hashlib.sha256(src.encode()).hexdigest()[:16]


class Registry:
    def __init__(self):
        self.features: list[Feature] = []
        self.inter: dict = {}       # x_name -> {"formula", "deps", "positions"}
        self.universes: dict = {}   # table -> fn(facts, season) -> [row dicts]
        self.group_meta: dict = {}
        self._names: dict = {}

    def feature(self, group, names, positions=None, sources=(), classes=(), status_dependent=False, table="pw",
                na_flag=False, usable=True, nullable=True, fill="fold_mean"):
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
            if n.split("_")[0] not in ENTITY[table]:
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
                                 f.na_flag, f.usable, f.nullable, f.fill, f.src_hash]).encode())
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


def discover(registry: Registry | None = None, path: Path | None = None) -> list[str]:
    """Import every scripts/fsg/*.py (no shared list to edit). A module that imports a banned reader is refused."""
    path = Path(path or FSG_DIR)
    loaded = []
    for p in sorted(path.glob("*.py")):
        if p.name.startswith("_"):
            continue
        src = p.read_text()
        bad = [b for b in BANNED_IMPORTS if b in src]
        if bad:
            raise ImportError(f"{p.name} uses {', '.join(bad)}: ranks, labels and benchmarks never reach a feature")
        name = "fsg_" + p.stem
        if name not in sys.modules:
            spec = importlib.util.spec_from_file_location(name, p)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
        loaded.append(p.stem)
    return loaded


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


def eval_formula(formula: str, values: dict):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            return values.get(n.id)
        if isinstance(n, ast.UnaryOp):
            v = ev(n.operand)
            return None if v is None else -v
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            if a is None or b is None or (isinstance(n.op, ast.Div) and b == 0):
                return None
            return _OPS[type(n.op)](a, b)
        if isinstance(n, ast.Call):
            args = [ev(a) for a in n.args]
            return None if any(a is None for a in args) else _FUNCS[n.func.id](*args)
        raise ValueError(type(n).__name__)
    return ev(ast.parse(formula, mode="eval"))


# ---------------------------------------------------------------------------------------------- compute
def _clean(v, name):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError(f"{name}: {v} (no NaN or infinity in the store; use null)")
        return float(f"{v:.5g}")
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
                cols[n].append(_clean(out.get(n), n))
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


def read_part(path, cols=None):
    """(header, keys, {col: values}); only the lines of the asked-for columns are parsed."""
    want = None if cols is None else set(cols)
    out = {}
    with gzip.open(path, "rt") as f:
        header = json.loads(f.readline())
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


def read_table(table, season, cols=None, root=None):
    """(ids: {key or id col: list}, {col: list}) for one table-season, the group parts merged by key."""
    root = Path(root or STORE)
    ps = parts(root, table, season)
    if not ps:
        return {}, {}
    kcols = KEYS[table]
    base_ids, data, order = None, {}, None
    for p in ps:
        _, keys, got = read_part(p, cols)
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
    return base_ids, data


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
    done = {"written": [], "skipped": []}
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
                        "hash": f.src_hash, "first_season": first, "coverage": cov}
    for n, x in reg.inter.items():
        missing = [d for d in x["deps"] if d not in feats]
        if missing:
            raise ValueError(f"{n}: formula reads unregistered {missing}")
        pos = x["positions"]
        if pos is None:
            sets = [set(feats[d]["positions"]) for d in x["deps"] if feats[d]["positions"] != "all"]
            pos = sorted(set.intersection(*sets)) if sets else "all"
        feats[n] = {"group": "x", "table": "x", "formula": x["formula"], "deps": x["deps"], "positions": pos,
                    "usable": all(feats[d]["usable"] for d in x["deps"]), "na_flag": False, "nullable": True,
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
def _source_of(name):
    """(table, stored name, join) for a feature column: o_* is the opponent's d_*."""
    e = name.split("_")[0]
    if e == "t":
        return "tw", name, "team"
    if e == "o":
        return "tw", "d_" + name[2:], "opp"
    if e == "g":
        return "gm", name, "game_id"
    return "pw", name, None


def matrix(pos, seasons, cols, impute="none", train=None, fill=None, root=None, manifest=None) -> dict:
    """One position's feature matrix: pw rows of that position joined to their team's t_*, the opponent's d_* (as o_*)
    and the game's g_*, plus x_* formulas. Refuses unknown, unusable, label and not-applicable columns.
    impute: "none" (nulls stay) or "fold_mean" (mean of the `train` rows, or the given `fill`; adds `<name>__na`
    where the manifest says na_flag). Returns {"ids": {...}, "cols": [names], "X": {name: list}, "fill": {...}}."""
    root = Path(root or STORE)
    man = manifest or load_manifest(root)
    F = man["features"]
    need = set()
    for c in cols:
        stored = "d_" + c[2:] if c.startswith("o_") else c
        meta = F.get(stored) if not c.startswith("x_") else F.get(c)
        if c.startswith(("y_", "bm_")) or meta is None:
            raise ValueError(f"{c}: not a feature in the manifest (labels and benchmarks are never inputs)")
        if not meta.get("usable", False):
            raise ValueError(f"{c}: marked unusable (an oracle column or a label)")
        if meta["positions"] != "all" and pos not in meta["positions"]:
            raise ValueError(f"{c}: not applicable to {pos}")
        if c.startswith("x_"):
            for d in meta["deps"]:
                need.add(d)
        else:
            need.add(c)
    by_table = {"pw": set(), "tw": set(), "gm": set()}
    for c in need:
        t, stored, _ = _source_of(c)
        by_table[t].add(stored)
    ids_out = {k: [] for k in KEYS["pw"] + IDS["pw"]}
    raw = {c: [] for c in need}
    for s in seasons:
        ids, pw = read_table("pw", s, sorted(by_table["pw"]), root)
        if not ids:
            continue
        tw_ids, tw = read_table("tw", s, sorted(by_table["tw"]), root) if by_table["tw"] else ({}, {})
        gm_ids, gm = read_table("gm", s, sorted(by_table["gm"]), root) if by_table["gm"] else ({}, {})
        tw_i = {k: i for i, k in enumerate(zip(tw_ids.get("season", []), tw_ids.get("week", []), tw_ids.get("team", [])))}
        gm_i = {k: i for i, k in enumerate(gm_ids.get("game_id", []))}
        for i in range(len(ids["pid"])):
            if ids["pos"][i] != pos:
                continue
            for k in ids_out:
                ids_out[k].append(ids.get(k, [None] * len(ids["pid"]))[i])
            for c in need:
                t, stored, join = _source_of(c)
                if t == "pw":
                    v = pw.get(stored, [None] * len(ids["pid"]))[i]
                elif t == "tw":
                    j = tw_i.get((ids["season"][i], ids["week"][i], ids[join][i]))
                    v = None if j is None else tw.get(stored, [None] * (j + 1))[j]
                else:
                    j = gm_i.get(ids["game_id"][i])
                    v = None if j is None else gm.get(stored, [None] * (j + 1))[j]
                raw[c].append(v)
    n = len(ids_out["pid"])
    X = {}
    for c in cols:
        if c.startswith("x_"):
            f = F[c]["formula"]
            X[c] = [eval_formula(f, {d: raw[d][i] for d in F[c]["deps"]}) for i in range(n)]
        else:
            X[c] = list(raw[c])
    out_cols, fills = list(cols), {}
    if impute == "fold_mean":
        if fill is None and train is None:
            raise ValueError("fold_mean needs `train` (which rows are the fold's training rows) or an exported `fill`")
        mask = None if train is None else [bool(train({k: ids_out[k][i] for k in ids_out})) for i in range(n)]
        for c in cols:
            if fill is not None and c in fill:
                m = fill[c]
            else:
                tv = [v for i, v in enumerate(X[c]) if v is not None and (mask is None or mask[i])]
                m = sum(tv) / len(tv) if tv else 0.0
            fills[c] = m
            stored = "d_" + c[2:] if c.startswith("o_") else c
            if F[stored].get("na_flag"):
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


def _diff(a, b, into):
    for n in a:
        d = sum(1 for x, y in zip(a[n], b[n]) if x != y)
        if d:
            into[n] = into.get(n, 0) + d


def truncation_check(facts, registry=None, seasons=None, weeks=None, groups=None, universe_fn=None) -> dict:
    """T1: {column: rows that changed} when week w's rows are rebuilt from facts truncated at w. Empty = no leak."""
    reg = registry or REGISTRY
    groups = groups or reg.groups()
    bad = {}
    for s in seasons:
        R = _rows_by_week(reg, facts, s, universe_fn)
        for w in sorted({r["week"] for rs in R.values() for r in rs}):
            if weeks and w not in weeks:
                continue
            tf = facts.truncated(s, w)
            for t in TABLES:
                rows = [r for r in R[t] if r["week"] == w]
                feats = [f for f in reg.by(table=t) if f.group in groups]
                if rows and feats:
                    _diff(compute(facts, feats, rows, t), compute(tf, feats, rows, t), bad)
    return bad


def poison_check(facts, registry=None, seasons=None, weeks=None, groups=None, universe_fn=None,
                 status_field="status") -> dict:
    """T2: {column: rows that changed} when every later number becomes 1e6 and every later status flips."""
    reg = registry or REGISTRY
    groups = groups or reg.groups()
    bad = {}
    for s in seasons:
        R = _rows_by_week(reg, facts, s, universe_fn)
        slots = sorted({(r["week"], r.get("kickoff_utc", "")) for rs in R.values() for r in rs})
        for w, ko in slots:
            if weeks and w not in weeks:
                continue
            pf = facts.poisoned(s, w, ko, status_field)
            for t in TABLES:
                rows = [r for r in R[t] if r["week"] == w and r.get("kickoff_utc", "") == ko]
                feats = [f for f in reg.by(table=t) if f.group in groups]
                if rows and feats:
                    _diff(compute(facts, feats, rows, t), compute(pf, feats, rows, t), bad)
    return bad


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
            import fs_facts
        except ImportError:
            sys.exit("the facts layer (scripts/fs_facts.py, Phase 2 job 2) is not built yet")
        seasons = _seasons(a.seasons)
        facts = fs_facts.load(seasons)
        res = build(facts, seasons, [g for g in a.groups.split(",") if g] or None, root=a.root, log=print)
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
