#!/usr/bin/env python3
"""gate.py: the deploy gate's offline suites, as CI runs them, with the network unreachable.

    python3 scripts/dev/gate.py [--tree DIR] [--no-numpy] [--extra tests.mod ...] [--only tests.mod ...]

The list is read from the tree's .github/workflows/board.yml: OFFLINE_TESTS (the deploy gate) and TRAIN_TESTS
(the feature store's suites, run by the numpy job only), so the local gate runs everything CI runs. Prints the "Ran N tests" line, OK or FAILED, and the failing tests only
(kind, name, last line of the traceback). Exit 0 only when every test passed.
Standard library only. See scripts/dev/README.md."""
import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CUT = 160

# Run inside the test process before unittest: any connection or lookup that is not loopback
# fails at once, whatever proxy or network the machine has.
NET_BLOCK = '''
import socket as _s
def _local(host):
    host = host.decode() if isinstance(host, bytes) else host
    return host in (None, "", "localhost", "::1") or str(host).startswith("127.")
def _guard(real):
    def call(self, addr, *a):
        if self.family != getattr(_s, "AF_UNIX", None) and not (isinstance(addr, tuple) and _local(addr[0])):
            raise OSError(101, "network blocked by scripts/dev: %r" % (addr,))
        return real(self, addr, *a)
    return call
def _lookup(real):
    def call(host, *a, **k):
        if not _local(host):
            raise _s.gaierror(-3, "network blocked by scripts/dev: %s" % (host,))
        return real(host, *a, **k)
    return call
_s.socket.connect = _guard(_s.socket.connect)
_s.socket.connect_ex = _guard(_s.socket.connect_ex)
_s.getaddrinfo = _lookup(_s.getaddrinfo)
'''
RUNNER = NET_BLOCK + "\nimport sys, unittest\nunittest.main(module=None, argv=['unittest'] + sys.argv[1:])\n"
PROXY_VARS = ("http_proxy", "https_proxy", "all_proxy")
BUILD_VARS = ("FAST_BUILD", "OTHER_TEAMS_BUDGET", "LEDGER_DIR")   # the build's switches never reach the tests (as in CI)


LISTS = ("OFFLINE_TESTS", "TRAIN_TESTS")   # the deploy gate's list, then the numpy job's extra (feature store) list


def env_list(yml_text: str, name: str) -> list[str]:
    """The test modules of one workflow env list (a folded `>-` block, or inline after `NAME:`)."""
    lines = yml_text.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith(name + ":"):
            ind = len(line) - len(line.lstrip())
            mods = [t for t in line.split(":", 1)[1].split() if t.startswith("tests.")]
            for nxt in lines[i + 1:]:
                if not nxt.strip() or len(nxt) - len(nxt.lstrip()) <= ind:
                    break
                mods += [t for t in nxt.split() if t.startswith("tests.")]
            return mods
    return []


def gate_list(yml_text: str) -> list[str]:
    """Every offline test module CI runs: the workflow's OFFLINE_TESTS list (the deploy gate) and its TRAIN_TESTS
    list (the numpy job only), in that order; or else the `python -m unittest` line naming tests.test_offline."""
    mods = []
    for name in LISTS:
        mods += [m for m in env_list(yml_text, name) if m not in mods]
    if mods:
        return mods
    for line in yml_text.splitlines():
        if "python -m unittest" in line and "tests.test_offline" in line.split():
            return [t for t in line.split("python -m unittest", 1)[1].split() if t.startswith("tests.")]
    return []


def clean_env(first_on_path=None, pycache=None) -> dict:
    """The environment without proxies or bytecode writes; `first_on_path` leads PYTHONPATH. With `pycache` (an
    empty folder), bytecode is looked up there only, so no `__pycache__` in the tree is ever read: a `.pyc` left by
    an earlier run passes Python's mtime-and-size check after a same-length edit made within the same second, and the
    tests would run the old code."""
    env = {k: v for k, v in os.environ.items() if k.lower() not in PROXY_VARS and k not in BUILD_VARS}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if pycache:
        env["PYTHONPYCACHEPREFIX"] = str(pycache)
    else:
        env.pop("PYTHONPYCACHEPREFIX", None)
    if first_on_path:
        env["PYTHONPATH"] = os.pathsep.join([str(first_on_path)] + [p for p in [env.get("PYTHONPATH")] if p])
    return env


def run_tests(tree, modules, no_numpy=False, timeout=1800) -> tuple[int, str]:
    """python -m unittest <modules> in `tree`, network blocked, every module compiled from its source (never a
    stale `.pyc`). Returns (exit code, unittest's report)."""
    with tempfile.TemporaryDirectory(prefix="gate_") as tmp:
        if no_numpy:
            Path(tmp, "numpy.py").write_text('raise ImportError("numpy hidden")\n')
        pyc = Path(tmp, ".pyc")   # a dot name: never importable from the numpy-hiding PYTHONPATH entry
        pyc.mkdir()
        try:
            p = subprocess.run([sys.executable, "-c", RUNNER, *modules], cwd=str(tree), capture_output=True,
                               text=True, timeout=timeout, env=clean_env(tmp if no_numpy else None, pyc))
        except subprocess.TimeoutExpired:
            return 124, f"timed out after {timeout}s"
    return p.returncode, p.stderr


def failures(report: str) -> list[tuple[str, str, str]]:
    """[(FAIL|ERROR, dotted test name, last line of its traceback)] from a unittest report, in order."""
    out, seen = [], set()
    for block in re.split(r"^={70}\n", report, flags=re.M)[1:]:
        m = re.match(r"(FAIL|ERROR): (.*)", block)
        if not m:
            continue
        raw = m.group(2).strip()
        dotted = re.search(r"\(([\w.]+)\)", raw)
        name, first = (dotted.group(1) if dotted else raw), raw.split()[0]
        if dotted and not name.endswith(first):          # older Pythons: "test_x (mod.Class)"
            name += "." + first
        parts = re.split(r"^-{70}\n", block, flags=re.M)
        lines = [ln.strip() for ln in (parts[1] if len(parts) > 1 else "").splitlines() if ln.strip()]
        if name not in seen:
            seen.add(name)
            out.append((m.group(1), name, lines[-1] if lines else ""))
    return out


def summary(report: str) -> tuple[str | None, str | None]:
    """("Ran N tests in Xs", "OK" or "FAILED (...)"), None where the report has no such line."""
    ran = re.search(r"^Ran \d+ tests? in [\d.]+s", report, re.M)
    verdict = re.findall(r"^(?:OK|FAILED)(?: \(.*\))?$", report, re.M)
    return (ran.group(0) if ran else None), (verdict[-1] if verdict else None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tree", type=Path, default=ROOT, help="the checkout to test (default: this one)")
    ap.add_argument("--no-numpy", action="store_true", help="hide numpy, as in CI")
    ap.add_argument("--extra", nargs="+", default=[], metavar="tests.mod", help="modules on top of the gate list")
    ap.add_argument("--only", nargs="+", default=[], metavar="tests.mod", help="run these in place of the gate list")
    ap.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args(argv)
    mods = list(a.only)
    if not mods:
        yml = a.tree / ".github" / "workflows" / "board.yml"
        mods = gate_list(yml.read_text()) if yml.exists() else []
        if not mods:
            print(f"gate: no unittest line naming tests.test_offline in {yml}")
            return 2
    mods += [m for m in a.extra if m not in mods]
    rc, report = run_tests(a.tree, mods, a.no_numpy, a.timeout)
    ran, verdict = summary(report)
    print(f"gate: {len(mods)} modules in {a.tree}, network blocked" + (", numpy hidden" if a.no_numpy else ""))
    if not ran:                                           # the run itself broke: show why, briefly
        for ln in report.strip().splitlines()[-5:]:
            print("  " + ln[:CUT])
        return rc or 1
    print(f"{ran} ... {verdict or 'exit ' + str(rc)}")
    for kind, name, why in failures(report):
        print(f"{kind} {name} | {why[:CUT]}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
