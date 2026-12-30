#!/usr/bin/env python3
"""Run the browser smoke tests on several worker processes (faster smoke, owner 30 Dec 2026: "speed up the browser
test before his deploy ... Never skip, disable or weaken a test"; reports/faster_smoke_timing.md).

    python tests/run_smoke.py --set guard  --workers 0 tests.test_page tests.test_week_timing_page   # before deploy
    python tests/run_smoke.py --set breaks --workers 0 tests.test_page tests.test_week_timing_page   # beside it
    python tests/run_smoke.py --set all    --workers 4 tests.test_page                               # locally

--set picks by tests/smoke_split.py's marker (guard: unmarked, breaks: @on_purpose, all). --workers N forks N
processes (0: os.cpu_count()) that take test ids from one queue, longest first by the last measured times
(reports/runs/faster-smoke/timing.json when present; a test it doesn't know goes first; without the file, load
order). Each worker runs a class's setUpClass once before its first test there (so REQUIRE_BROWSER=1 without a
browser fails every test it would have run) and tearDownClass when the queue is empty. Nothing about a test is
changed: its own assertions, subprocess timeouts and smoke*.mjs checks run as they are.

Prints one line per test as it finishes, then every failure and error with its traceback and a unittest-style
summary. Exits 1 on any failure, error or unexpected success, when the number of tests run differs from the number
selected (a worker that died), or when nothing was selected. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import queue
import sys
import time
import traceback
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]   # tests.<module> names, as unittest from the root

import smoke_split  # noqa: E402

TIMES = ROOT / "reports" / "runs" / "faster-smoke" / "timing.json"
POLL = 2.0          # seconds between liveness checks while waiting for results


def known_times(path: Path = TIMES) -> dict:
    """{test id: seconds} from the last measured run; {} when the file is missing or unreadable."""
    try:
        tests = json.loads(path.read_text()).get("tests", {})
        return {k: float(v.get("wall_s", 0)) for k, v in tests.items() if isinstance(v, dict)}
    except (OSError, ValueError, AttributeError):
        return {}


def ordered(tests: list, times: dict) -> list:
    """Longest first; a test with no measured time first of all (it may be long); ties keep load order."""
    if not times:
        return list(tests)
    return sorted(tests, key=lambda t: (t.id() in times, -times.get(t.id(), 0.0)))


class _Result(unittest.TestResult):
    """One test's outcome as plain data (sent back through a queue)."""

    def __init__(self):
        super().__init__()
        self.outcomes = []            # (kind, label, text): kind fail | error | skip | xfail | xpass

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.outcomes.append(("fail", str(test), self.failures[-1][1]))

    def addError(self, test, err):
        super().addError(test, err)
        self.outcomes.append(("error", str(test), self.errors[-1][1]))

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            kind = "fail" if issubclass(err[0], test.failureException) else "error"
            store = self.failures if kind == "fail" else self.errors
            self.outcomes.append((kind, str(subtest), store[-1][1]))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.outcomes.append(("skip", str(test), reason))

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.outcomes.append(("xfail", str(test), ""))

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.outcomes.append(("xpass", str(test), ""))


def _status(outcomes) -> str:
    kinds = [k for k, _, _ in outcomes]
    for k in ("error", "fail", "xpass", "skip", "xfail"):
        if k in kinds:
            return k
    return "ok"


def _worker(tests: list, todo, done, wid: int) -> None:
    """Runs tests by index from todo until it reads None; one message per test, then ('end', wid, errors)."""
    ready = {}        # class -> None (set up) | ("skip", reason) | ("error", traceback)
    modules = {}      # module name -> None | traceback
    end_errors = []
    while True:
        i = todo.get()
        if i is None:
            break
        test = tests[i]
        t0 = time.monotonic()
        cls = type(test)
        state = None
        if not smoke_split.loader_failure(test):
            mod = cls.__module__
            if mod not in modules:
                modules[mod] = None
                setup = getattr(sys.modules.get(mod), "setUpModule", None)
                if setup:
                    try:
                        setup()
                    except Exception:                               # noqa: BLE001
                        modules[mod] = traceback.format_exc()
            if modules[mod]:
                state = ("error", f"setUpModule ({mod}) failed:\n{modules[mod]}")
            elif cls not in ready:
                ready[cls] = None
                if not getattr(cls, "__unittest_skip__", False):
                    try:
                        cls.setUpClass()
                    except unittest.SkipTest as e:
                        ready[cls] = ("skip", str(e))
                    except Exception:                               # noqa: BLE001
                        ready[cls] = ("error", f"setUpClass ({cls.__qualname__}) failed:\n{traceback.format_exc()}")
            state = state or ready.get(cls)
        if state:
            outcomes = [("skip" if state[0] == "skip" else "error", str(test), state[1])]
        else:
            res = _Result()
            try:
                test(res)
            except Exception:                                       # noqa: BLE001  (never lose a test's outcome)
                res.outcomes.append(("error", str(test), traceback.format_exc()))
            outcomes = res.outcomes
        done.put(("test", wid, i, _status(outcomes), round(time.monotonic() - t0, 2), outcomes))
    for cls, st in ready.items():
        if st is None and not getattr(cls, "__unittest_skip__", False):
            try:
                cls.tearDownClass()
            except Exception:                                       # noqa: BLE001
                end_errors.append(("error", f"tearDownClass ({cls.__qualname__})", traceback.format_exc()))
    for mod, st in modules.items():
        tear = getattr(sys.modules.get(mod), "tearDownModule", None)
        if st is None and tear:
            try:
                tear()
            except Exception:                                       # noqa: BLE001
                end_errors.append(("error", f"tearDownModule ({mod})", traceback.format_exc()))
    done.put(("end", wid, end_errors))


def run(names, which: str = "all", workers: int = 0, times: dict | None = None, out=None) -> int:
    """Runs the selected tests and prints the report; the exit code (0 only when everything passed)."""
    out = out or sys.stdout
    every = smoke_split.load(names)
    tests = ordered(smoke_split.select(every, which), known_times() if times is None else times)
    n = len(tests)
    print(f"run_smoke: set {which}: {n} of {len(every)} tests from {' '.join(names)}", file=out, flush=True)
    if not n:
        print("run_smoke: no tests selected", file=out, flush=True)
        return 1
    workers = max(1, min(workers or os.cpu_count() or 1, n))
    ctx = mp.get_context("fork")
    todo, done = ctx.Queue(), ctx.Queue()
    for i in range(n):
        todo.put(i)
    for _ in range(workers):
        todo.put(None)
    t0 = time.monotonic()
    procs = [ctx.Process(target=_worker, args=(tests, todo, done, w), daemon=True) for w in range(workers)]
    for p in procs:
        p.start()
    print(f"run_smoke: {workers} workers", file=out, flush=True)
    results, ended, problems = {}, set(), []
    while len(ended) < workers:
        try:
            msg = done.get(timeout=POLL)
        except queue.Empty:
            dead = [w for w, p in enumerate(procs) if not p.is_alive() and w not in ended]
            if dead:
                time.sleep(1.0)                        # let anything a dead worker sent arrive
                while True:
                    try:
                        msg = done.get_nowait()
                    except queue.Empty:
                        break
                    if msg[0] == "test":
                        results[msg[2]] = msg
                    else:
                        ended.add(msg[1])
                        problems.extend(msg[2])
                for w in dead:
                    if w not in ended:
                        ended.add(w)
                        problems.append(("error", f"worker {w}",
                                         f"worker {w} exited with code {procs[w].exitcode} before finishing"))
            continue
        if msg[0] == "test":
            _, wid, i, status, secs, outcomes = msg
            results[i] = msg
            print(f"{status:<5} {secs:7.1f}s  [w{wid}] {tests[i].id()}", file=out, flush=True)
        else:
            ended.add(msg[1])
            problems.extend(msg[2])
    for p in procs:
        p.join(timeout=10)
    wall = time.monotonic() - t0
    counts = {"fail": 0, "error": 0, "skip": 0, "xfail": 0, "xpass": 0}
    shown = []
    for i in sorted(results):
        for kind, label, text in results[i][5]:
            counts[kind] += 1
            if kind in ("fail", "error"):
                shown.append((kind, label, text))
    for kind, label, text in problems:
        counts[kind] += 1
        shown.append((kind, label, text))
    for kind, label, text in shown:
        print("=" * 70, file=out)
        print(f"{'FAIL' if kind == 'fail' else 'ERROR'}: {label}", file=out)
        print("-" * 70, file=out)
        print(text.rstrip(), file=out)
    missing = [tests[i].id() for i in range(n) if i not in results]
    for m in missing:
        print(f"run_smoke: never ran: {m}", file=out)
    print("-" * 70, file=out)
    print(f"Ran {len(results)} tests in {wall:.3f}s ({workers} workers; selected {n})", file=out)
    words = (("fail", "failures"), ("error", "errors"), ("skip", "skipped"), ("xfail", "expected failures"),
             ("xpass", "unexpected successes"))
    extra = [f"{word}={counts[k]}" for k, word in words if counts[k]]
    ok = not (counts["fail"] or counts["error"] or counts["xpass"] or missing) and len(results) == n
    print(("OK" if ok else "FAILED") + (f" ({', '.join(extra)})" if extra else ""), file=out, flush=True)
    if len(results) != n:
        print(f"run_smoke: ran {len(results)} of {n} selected tests", file=out, flush=True)
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--set", dest="which", choices=smoke_split.SETS, default="all")
    ap.add_argument("--workers", type=int, default=0, help="worker processes (0: os.cpu_count())")
    ap.add_argument("modules", nargs="+", help="dotted test module names, e.g. tests.test_page")
    a = ap.parse_args(argv)
    os.chdir(ROOT)
    return run(a.modules, a.which, a.workers)


if __name__ == "__main__":
    sys.exit(main())
