#!/usr/bin/env python3
"""mutate.py: break one rule at a time in a scratch copy of the tree and expect a test to fail.

    python3 scripts/dev/mutate.py SPEC [--tree DIR] [--only ID ...] [--no-numpy]

SPEC is a file holding a JSON or Python-literal list of
    {"id": "N1", "what": "the rule broken, in words", "file": "scripts/x.py",
     "old": "text found exactly once", "new": "its replacement", "tests": ["tests.test_x"]}
(a 6-tuple in that order works too, and a leading `NAME =` is ignored).
The worktree is never touched: the tree is copied once, each mutation is applied to the copy, the
named test modules run with the network blocked, and the file is restored. A test that already
fails before any mutation does not count as a catch.
Prints "id: caught|MISSED | what | first failing test", then "N of M caught". Exit 1 on a miss.
Standard library only. See scripts/dev/README.md."""
import argparse
import ast
import importlib.util
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEYS = ("id", "what", "file", "old", "new", "tests")
SKIP = shutil.ignore_patterns(".git", ".cache", ".claude", "__pycache__", "node_modules")
CUT = 160


def _sibling(name: str):
    """scripts/dev/<name>.py under a private module name (the product has its own scripts/ on sys.path)."""
    if "dev_" + name not in sys.modules:
        spec = importlib.util.spec_from_file_location("dev_" + name, Path(__file__).with_name(name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules["dev_" + name] = mod
        spec.loader.exec_module(mod)
    return sys.modules["dev_" + name]


G = _sibling("gate")


def load_spec(text: str) -> list[dict]:
    """The mutations in a spec file's text; raises ValueError on a malformed entry."""
    try:
        spec = json.loads(text)
    except ValueError:
        spec = ast.literal_eval(re.sub(r"\A\s*\w+\s*=\s*", "", text).strip())
    rows = []
    for m in spec:
        m = dict(zip(KEYS, m)) if isinstance(m, (list, tuple)) else dict(m)
        missing = [k for k in KEYS if k not in m]
        if missing:
            raise ValueError(f"mutation {m.get('id', '?')}: missing {', '.join(missing)}")
        m["tests"] = [m["tests"]] if isinstance(m["tests"], str) else list(m["tests"])
        rows.append(m)
    return rows


def run(src, spec: list[dict], no_numpy=False, out=print, timeout=900) -> tuple[int, int]:
    """Apply each mutation to a scratch copy of `src`; returns (caught, total)."""
    caught = 0
    with tempfile.TemporaryDirectory(prefix="mutate_") as tmp:
        tree = Path(tmp) / "tree"
        shutil.copytree(src, tree, ignore=SKIP, symlinks=True)
        mods = sorted({t for m in spec for t in m["tests"]})
        rc0, rep0 = G.run_tests(tree, mods, no_numpy, timeout)
        before = {name for _, name, _ in G.failures(rep0)}
        if rc0 and not before:
            out(f"baseline: the tests do not run unmutated: {(rep0.strip().splitlines() or ['?'])[-1][:CUT]}")
        elif before:
            out(f"baseline: {len(before)} already failing, not counted: {', '.join(sorted(before)[:3])}"[:CUT * 2])
        for m in spec:
            path = tree / m["file"]
            text = path.read_text() if path.is_file() else ""
            n = text.count(m["old"])
            if n != 1:
                out(f"{m['id']}: MISSED | {m['what']} | not applied: old text found {n} times in {m['file']}")
                continue
            path.write_text(text.replace(m["old"], m["new"]))
            try:
                rc, rep = G.run_tests(tree, m["tests"], no_numpy, timeout)
            finally:
                path.write_text(text)
            new = [name for _, name, _ in G.failures(rep) if name not in before]
            first = new[0] if new else ("the tests did not run" if rc and not rc0 and not G.failures(rep) else None)
            caught += bool(first)
            out(f"{m['id']}: {'caught' if first else 'MISSED'} | {m['what']} | {first or 'no test failed'}")
    out(f"{caught} of {len(spec)} caught")
    return caught, len(spec)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec", type=Path)
    ap.add_argument("--tree", type=Path, default=ROOT, help="the checkout to mutate a copy of (default: this one)")
    ap.add_argument("--only", nargs="+", default=[], metavar="ID")
    ap.add_argument("--no-numpy", action="store_true")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per test run")
    a = ap.parse_args(argv)
    try:
        spec = load_spec(a.spec.read_text())
    except (OSError, ValueError, SyntaxError) as e:
        print(f"mutate: cannot read {a.spec}: {e}")
        return 2
    spec = [m for m in spec if not a.only or str(m["id"]) in a.only]
    if not spec:
        print("mutate: no mutations to run")
        return 2
    caught, total = run(a.tree, spec, a.no_numpy, timeout=a.timeout)
    return 0 if caught == total else 1


if __name__ == "__main__":
    sys.exit(main())
