#!/usr/bin/env python3
"""boards.py: build the boards offline, compare two builds, list the page's texts, make a snapshot.

    python3 scripts/dev/boards.py build --tree DIR --cache SNAPSHOT --out DIR [--teams 11 | all]
    python3 scripts/dev/boards.py diff BEFORE AFTER [--ignore key,key]
    python3 scripts/dev/boards.py texts DIR [--max 140] [--over]
    python3 scripts/dev/boards.py snapshot --from .cache --to DIR

build never touches the checkout or the snapshot: it copies both to a scratch folder (one private
copy of the snapshot at a time, removed afterwards), blocks the network and freezes the clock at
the snapshot's time, so two builds of the same tree give the same boards.
Standard library only. See scripts/dev/README.md."""
import argparse
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

CUT = 160
ABSENT = type("Absent", (), {"__repr__": lambda self: "<absent>"})()
SKIP = shutil.ignore_patterns(".git", ".cache", ".claude", "__pycache__", "node_modules")
META = "SNAPSHOT.json"
OUTPUTS = ("board.json", "teams.json", "signals.json", "build.log")
# Where the page's cards, suggestion titles and whys sit on a board.
TEXTS = (
    (r"late_swap\[\d+\]\.text", "card"),
    (r"qb_changes\[\d+\]\.(why|source)", "card"),
    (r"players\[\d+\]\.flags\[\d+\]\.text", "card"),
    (r"suggestions\.\w+\[\d+\]\.text", "title"),
    (r"suggestions\.\w+\[\d+\]\.why", "why"),
    (r"future\.weeks\[\d+\]\.suggestions\[\d+\]\.text", "title"),
    (r"future\.weeks\[\d+\]\.suggestions\[\d+\]\.why", "why"),
)


def _sibling(name: str):
    """scripts/dev/<name>.py under a private module name (the product has its own scripts/ on sys.path)."""
    if "dev_" + name not in sys.modules:
        spec = importlib.util.spec_from_file_location("dev_" + name, Path(__file__).with_name(name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules["dev_" + name] = mod
        spec.loader.exec_module(mod)
    return sys.modules["dev_" + name]


# ---------------------------------------------------------------- shared helpers
def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> float:
    dt = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()


def snapshot_now(snap: Path) -> float:
    """The time a build from this snapshot runs at: SNAPSHOT.json's "now", else the newest
    top-level file's time rounded up to the next 5 minutes."""
    meta = Path(snap) / META
    if meta.exists():
        return parse_iso(json.loads(meta.read_text())["now"])
    newest = max((f.stat().st_mtime for f in Path(snap).iterdir() if f.is_file()), default=0.0)
    return float(math.ceil(newest / 300) * 300)


def board_files(d) -> dict[str, Path]:
    """{team: file} for a build's folder: boards/{id}.json, else the lone board.json as "owner"."""
    d = Path(d)
    files = {f.stem: f for f in (d / "boards").glob("*.json")} if (d / "boards").is_dir() else {}
    if not files and (d / "board.json").exists():
        files = {"owner": d / "board.json"}
    return dict(sorted(files.items(), key=lambda kv: (not kv[0].isdigit(), int(kv[0]) if kv[0].isdigit() else 0, kv[0])))


def leaves(x, path=""):
    """(path, value) for every leaf of a board, e.g. ("suggestions.week[0].why", "...")."""
    if isinstance(x, dict) and x:
        for k, v in x.items():
            yield from leaves(v, f"{path}.{k}" if path else str(k))
    elif isinstance(x, list) and x:
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, x


def walk(a, b, path, out, ignore=()):
    """Append (path, before, after) to `out` for every leaf that differs; a missing side is ABSENT."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in ignore:
                walk(a.get(k, ABSENT), b.get(k, ABSENT), f"{path}.{k}" if path else str(k), out, ignore)
    elif isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            walk(a[i] if i < len(a) else ABSENT, b[i] if i < len(b) else ABSENT, f"{path}[{i}]", out, ignore)
    elif a is ABSENT and isinstance(b, (dict, list)) and b:
        walk(type(b)(), b, path, out, ignore)
    elif b is ABSENT and isinstance(a, (dict, list)) and a:
        walk(a, type(a)(), path, out, ignore)
    elif a is ABSENT or b is ABSENT or a != b or isinstance(a, bool) != isinstance(b, bool):
        out.append((path, a, b))


def is_text(v) -> bool:
    """Words for a reader (a card, a title, a reason), not an id, a number or a timestamp."""
    return isinstance(v, str) and " " in v.strip() and any(c.isalpha() for c in v)


def show(v) -> str:
    s = v if isinstance(v, str) else repr(v) if v is ABSENT else json.dumps(v, ensure_ascii=False)
    s = " ".join(s.split())
    return s if len(s) <= CUT else s[:CUT - 1] + "…"


def sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+", str(text).strip()) if s])


def team_list(teams, everyone) -> str:
    return "all" if len(everyone) > 1 and list(teams) == list(everyone) else ",".join(teams)


# ---------------------------------------------------------------- diff
def diff(before, after, ignore=(), limit=200, out=print) -> int:
    """Compare two builds. 0 when every team's board is identical, 1 when not, 2 when there is nothing to compare."""
    A, B = board_files(before), board_files(after)
    teams = [t for t in list(A) + [t for t in B if t not in A]]
    if not teams:
        out(f"diff: no boards under {before} or {after}")
        return 2
    same, texts = 0, {}
    out("team | sections that differ (fields)")
    for t in teams:
        if t not in A or t not in B:
            out(f"{t} | no board {'before' if t not in A else 'after'}")
            continue
        d = []
        walk(json.loads(A[t].read_text()), json.loads(B[t].read_text()), "", d, ignore)
        if not d:
            same += 1
            out(f"{t} | identical")
            continue
        sections = {}
        for path, _, _ in d:
            key = re.split(r"[.\[]", path, maxsplit=1)[0]
            sections[key] = sections.get(key, 0) + 1
        out(f"{t} | " + ", ".join(f"{k} {n}" for k, n in sorted(sections.items(), key=lambda kv: -kv[1])))
        for path, a, b in d:
            if is_text(a) or is_text(b):
                texts.setdefault((path, show(a), show(b)), []).append(t)
    if texts:
        out("changed texts: team | where | before | after")
        rows = list(texts.items())
        for (path, a, b), ts in rows[:limit or None]:
            out(f"{team_list(ts, teams)} | {path} | {a} | {b}")
        if limit and len(rows) > limit:
            out(f"... {len(rows) - limit} more changed texts (--limit 0 shows all)")
    out(f"{same} of {len(teams)} identical")
    return 0 if same == len(teams) else 1


# ---------------------------------------------------------------- texts
def texts(d, cap=140, over_only=False, out=print) -> tuple[int, int]:
    """Every card, suggestion title and why on each board with its length and sentence count.
    Returns (texts, over the cap)."""
    files = board_files(d)
    seen = {}
    for t, f in files.items():
        for path, v in leaves(json.loads(f.read_text())):
            kind = next((k for pat, k in TEXTS if re.fullmatch(pat, path)), None)
            if kind and isinstance(v, str) and v.strip():
                seen.setdefault((path, kind, v), []).append(t)
    over = sum(1 for (_, _, v) in seen if len(v) > cap)
    out("flag | team | where | kind | chars | sentences | text")
    for (path, kind, v), ts in seen.items():
        if len(v) > cap or not over_only:
            out(f"{'OVER' if len(v) > cap else 'ok'} | {team_list(ts, list(files))} | {path} | {kind} | {len(v)} | {sentences(v)} | {show(v)}")
    out(f"{len(seen)} texts on {len(files)} boards, {over} over {cap} characters")
    return len(seen), over


# ---------------------------------------------------------------- snapshot
def snapshot(src, dst, out=print) -> int:
    src, dst = Path(src), Path(dst)
    if not src.is_dir() or dst.exists():
        out(f"snapshot: {src} is not a folder" if not src.is_dir() else f"snapshot: {dst} exists already")
        return 2
    shutil.copytree(src, dst, symlinks=True)              # copy2: file times are kept, the clock comes from them
    now = snapshot_now(dst)
    (dst / META).write_text(json.dumps({"now": iso(now), "from": str(src.resolve())}, indent=1))
    files = [f for f in dst.rglob("*") if f.is_file()]
    out(f"snapshot | {dst} | {len(files)} files | {sum(f.stat().st_size for f in files) / 1e6:.0f} MB | clock {iso(now)}")
    return 0


# ---------------------------------------------------------------- build
def _run(tree: str, out: str, now: float, others: float) -> None:
    """Inside the scratch copy: scripts/build_board.py with the network blocked and the clock frozen.
    Sleeper's /v1 answers come from the cache copy (what the snapshot's live build fetched)."""
    import datetime as _dt
    import runpy
    root, here = Path(tree), str(Path(__file__).resolve().parent)
    exec(_sibling("gate").NET_BLOCK, {})
    sys.dont_write_bytecode = True
    sys.path[:] = [str(root / "scripts")] + [p for p in sys.path if p != here]
    real = _dt.datetime

    class Frozen(real):
        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(now, tz)

        @classmethod
        def utcnow(cls):
            return cls.fromtimestamp(now, timezone.utc).replace(tzinfo=None)

    time.time = lambda: now
    _dt.datetime = Frozen
    import sources
    blocked, served, missing = [], [], []

    def no_net(url, tries=4):
        blocked.append(url)
        raise OSError("network blocked: " + url)

    def cached_sleeper(self, path):
        f = self.cache_dir / ("sleeper_" + re.sub(r"[^A-Za-z0-9]", "_", path.strip("/")) + ".json")
        self.refreshed.setdefault("Sleeper", {"fetched_at": sources.iso(sources._now())})
        if path == "/state/nfl":
            return {}
        if path.endswith("/traded_picks"):
            return []
        if f.exists():
            served.append(path)
            return json.loads(f.read_text())
        missing.append(path)
        raise OSError("not in the cache copy: " + path)

    sources._get = no_net
    sources.Fetcher.sleeper = cached_sleeper
    import league_boards as LB
    t0, status = time.monotonic(), {"owner": None, "teams": {}}
    write_board, build_others = LB.write_board, LB.build_others

    def timed_write(board, rid, *a, **k):
        r = write_board(board, rid, *a, **k)
        if status["owner"] is None:
            status.update(owner=rid, week=board.get("week"))
            status["teams"][str(rid)] = {"built": True, "seconds": round(time.monotonic() - t0, 1)}
        return r

    def kept_others(*a, **k):
        st = build_others(*a, **k)
        status["teams"].update({str(rid): s for rid, s in st.items()})
        return st

    LB.write_board, LB.build_others = timed_write, kept_others
    sys.argv = ["build_board.py", "--out", str(Path(out) / "board.json"), "--others-budget", str(others)]
    try:
        runpy.run_path(str(root / "scripts" / "build_board.py"), run_name="__main__")
    finally:
        print(f"served from cache: {len(served)}; missing: {sorted(set(missing))[:10]}; blocked calls: {len(blocked)}")
        print("DEVSTATUS " + json.dumps(status))


def _alive(pid_file: Path) -> bool:
    try:
        os.kill(int(pid_file.read_text()), 0)
        return True
    except (OSError, ValueError):
        return False


def build(tree, cache, out_dir, teams="all", now=None, budget=1500.0, work=None, timeout=3600, out=print) -> int:
    tree, cache, out_dir = Path(tree).resolve(), Path(cache).resolve(), Path(out_dir).resolve()
    if not (tree / "scripts" / "build_board.py").exists() or not cache.is_dir():
        out(f"build: {tree} is not a checkout" if cache.is_dir() else f"build: no snapshot at {cache}")
        return 2
    now = parse_iso(now) if now else snapshot_now(cache)
    scratch = Path(work or tempfile.gettempdir()) / "fantasy_dev_build"
    if scratch.exists():
        if _alive(scratch / "pid"):
            out(f"build: another build is using {scratch} (one snapshot copy at a time); wait for it")
            return 2
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    t0 = time.monotonic()
    try:
        (scratch / "pid").write_text(str(os.getpid()))
        shutil.copytree(tree, scratch / "tree", ignore=SKIP, symlinks=True)
        shutil.copytree(cache, scratch / "cache", symlinks=True)
        os.symlink(scratch / "cache", scratch / "tree" / ".cache")
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in [out_dir / n for n in OUTPUTS] + list((out_dir / "boards").glob("*.json")):
            old.unlink(missing_ok=True)
        env = _sibling("gate").clean_env()
        env["FAST_BUILD"] = "1"
        owner_only = str(teams) != "all"
        with open(out_dir / "build.log", "w") as log:
            try:
                rc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "_run", str(scratch / "tree"),
                                     str(out_dir), repr(now), "0" if owner_only else str(budget)],
                                    cwd=scratch / "tree", env=env, stdout=log, stderr=subprocess.STDOUT,
                                    timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                rc = 124
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    lines = (out_dir / "build.log").read_text(errors="replace").splitlines()
    st = next((json.loads(ln[10:]) for ln in reversed(lines) if ln.startswith("DEVSTATUS ")), {"owner": None, "teams": {}})
    rows = {t: s for t, s in st["teams"].items() if not (owner_only and str(s.get("reason", "")).startswith("skipped"))}
    owner = str(st["owner"])
    out("team | result | seconds")
    for t in sorted(rows, key=lambda t: (t != owner, int(t) if t.isdigit() else 0)):
        s = rows[t]
        ok = s.get("built") and (out_dir / "boards" / f"{t}.json").exists()
        out(f"{t}{' (owner)' if t == owner else ''} | {'built' if ok else 'failed: ' + str(s.get('reason') or 'no board written')}"
            f" | {s.get('seconds', '-')}")
        s["built"] = bool(ok)
    built = sum(1 for s in rows.values() if s["built"])
    if st["owner"] is None:
        out("owner | failed: the build stopped before the owner's board (last lines of the log follow)")
        for ln in [ln for ln in lines if not ln.startswith("DEVSTATUS")][-5:]:
            out("  " + ln[:300])
    if owner_only and st["owner"] is not None and str(teams) not in (owner, "owner"):
        out(f"note: --teams {teams} is not a team this build can single out; built the owner's board (team {owner})")
    out(f"{built} of {max(len(rows), 1)} built | Week {st.get('week')} | clock {iso(now)} | {time.monotonic() - t0:.0f}s"
        f" | log {out_dir / 'build.log'}")
    return 0 if rc == 0 and rows and built == len(rows) else 1


# ---------------------------------------------------------------- command line
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["_run"]:                               # the build's own child process
        _run(argv[1], argv[2], float(argv[3]), float(argv[4]))
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="offline build of a checkout's boards from a cache snapshot")
    b.add_argument("--tree", required=True, type=Path)
    b.add_argument("--cache", required=True, type=Path, help="a snapshot of .cache (never written to)")
    b.add_argument("--out", required=True, type=Path)
    b.add_argument("--teams", default="all", help="'all', or the owner's roster id for the owner's board alone")
    b.add_argument("--now", help="freeze the clock here (ISO, UTC) instead of at the snapshot's time")
    b.add_argument("--budget", type=float, default=1500.0, help="seconds for the other teams' boards")
    b.add_argument("--work", type=Path, help="where the scratch copies go (default: the temp folder)")
    d = sub.add_parser("diff", help="compare two builds, team by team")
    d.add_argument("before", type=Path)
    d.add_argument("after", type=Path)
    d.add_argument("--ignore", default="", help="keys to leave out at any depth, e.g. generated_at,sources")
    d.add_argument("--limit", type=int, default=200, help="changed texts shown (0: all)")
    t = sub.add_parser("texts", help="every card, suggestion title and why, with length and sentences")
    t.add_argument("dir", type=Path)
    t.add_argument("--max", type=int, default=140, help="flag texts longer than this")
    t.add_argument("--over", action="store_true", help="show only the flagged texts")
    t.add_argument("--strict", action="store_true", help="exit 1 when any text is over the cap")
    s = sub.add_parser("snapshot", help="copy a checkout's cache so later builds can run from it")
    s.add_argument("--from", dest="src", required=True, type=Path)
    s.add_argument("--to", dest="dst", required=True, type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        return build(a.tree, a.cache, a.out, a.teams, a.now, a.budget, a.work)
    if a.cmd == "diff":
        return diff(a.before, a.after, tuple(k for k in a.ignore.split(",") if k), a.limit)
    if a.cmd == "texts":
        n, over = texts(a.dir, a.max, a.over)
        return 2 if not n and not board_files(a.dir) else 1 if a.strict and over else 0
    return snapshot(a.src, a.dst)


if __name__ == "__main__":
    sys.exit(main())
