"""Which browser smoke tests run before the deploy and which run beside it (faster smoke, owner 30 Dec 2026: "speed up
the browser test before his deploy ... Never skip, disable or weaken a test"; reports/faster_smoke_timing.md).

A test that only breaks the page on purpose and asserts the smoke test fails is marked @on_purpose: it runs in
board.yml's smoke-breaks job on every pull request and push (`python tests/run_smoke.py --set breaks`). Every other
test, a test that renders a passing page first (mixed) included, is a guard: it runs in the build job before the
deploy (`--set guard`). tests/test_smoke_split.py holds the split: the two sets partition both modules, and a test
is marked exactly when it reaches a deliberate break (run_smoke, run_timing) and never a passing render.
Standard library only; no browser needed to load or select.
"""
from __future__ import annotations

import unittest

MARK = "smoke_breaks"
SETS = ("guard", "breaks", "all")


def on_purpose(fn):
    """Marks a test that breaks the page on purpose and asserts the smoke test fails (off the deploy path)."""
    setattr(fn, MARK, True)
    return fn


def flatten(suite) -> list:
    """Every test case in a (nested) suite, in load order."""
    out = []
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            out.extend(flatten(t))
        else:
            out.append(t)
    return out


def load(names) -> list:
    """The test cases of the named modules (dotted names, as unittest takes them)."""
    return flatten(unittest.defaultTestLoader.loadTestsFromNames(list(names)))


def is_break(test) -> bool:
    """A marked test. A loader failure (an import error) is never a break: it fails every set."""
    method = getattr(test, getattr(test, "_testMethodName", ""), None)
    return bool(getattr(method, MARK, False))


def loader_failure(test) -> bool:
    return type(test).__name__ in ("_FailedTest", "ModuleImportFailure", "_ErrorHolder")


def select(tests, which: str) -> list:
    """guard: every unmarked test; breaks: every marked one; all: both. A loader failure is in every set."""
    if which not in SETS:
        raise ValueError(f"unknown set {which!r} (one of {', '.join(SETS)})")
    if which == "all":
        return list(tests)
    want = which == "breaks"
    return [t for t in tests if loader_failure(t) or is_break(t) == want]
