#!/usr/bin/env python3
"""PR-ready check: the deploy gate in both modes, the docs check and a merge check, in three lines.

Run before every PR from any checkout (reports/harness_review.md R5; owner, 27 Dec 2026: "Harness: Build
both (Recommended)") and paste its three lines in the PR body:

    python3 scripts/dev/pr_ready.py                     # full gate list, against origin/main
    python3 scripts/dev/pr_ready.py --only tests.test_dev_tools tests.test_protocol    # narrow branch
    python3 scripts/dev/pr_ready.py --base origin/main --verbose                       # show each tool's tail

It runs, from the repo root:
  (a) scripts/dev/gate.py             (with numpy, as CI's numpy job)
  (b) scripts/dev/gate.py --no-numpy  (numpy hidden, as the deploy gate)
  (c) scripts/dev/docs_check.py --base REF
  (d) git merge-tree --write-tree --name-only HEAD REF  (exit 0 clean, 1 conflicts)
and prints exactly three lines, nothing else unless --verbose:

    gate: PASS | numpy: Ran N tests in Xs OK | no numpy: Ran N tests in Xs OK
    docs: PASS | missing lines and tokens: 0
    merge: PASS | no conflicts with origin/main

FAIL takes PASS's place with the failing mode, the missing count or the conflicted files. A gate run
without a 'Ran' line, a tool that cannot start and one that times out are FAILs, never a crash.
Exit 0 only when all three pass, else 1. Standard library only.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / "scripts" / "dev"
GATE_TIMEOUT = 2400          # seconds per gate run (gate.py's own default is 1800)
TOOL_TIMEOUT = 600           # docs check and merge-tree
CUT = 160
VERBOSE = False


def _run(cmd: list[str], timeout: int) -> tuple[int | None, str]:
    """(exit code, stdout + stderr); exit None with the reason when the tool can't start or times out."""
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"timed out after {timeout}s"
    except OSError as e:
        return None, f"could not start ({e.__class__.__name__}: {e})"
    out = (p.stdout or "") + (p.stderr or "")
    if VERBOSE:
        print(f"$ {' '.join(cmd)}  (exit {p.returncode})", file=sys.stderr)
        for ln in out.strip().splitlines()[-8:]:
            print("  " + ln[:CUT], file=sys.stderr)
    return p.returncode, out


def gate_mode(no_numpy: bool, only: list[str]) -> tuple[bool, str]:
    """One gate.py run: (passed, 'Ran N tests in Xs OK' or why it failed)."""
    cmd = [sys.executable, str(DEV / "gate.py")] + (["--no-numpy"] if no_numpy else [])
    if only:
        cmd += ["--only", *only]
    rc, out = _run(cmd, GATE_TIMEOUT)
    if rc is None:
        return False, out
    m = re.search(r"^(Ran \d+ tests? in [\d.]+s) \.\.\. (.*)$", out, re.M)
    if not m:
        last = (out.strip().splitlines() or ["no output"])[-1]
        return False, f"no 'Ran' line (exit {rc}: {last[:80]})"
    verdict = m.group(2).strip()
    ok = rc == 0 and verdict.startswith("OK")
    text = f"{m.group(1)} {verdict}"
    if rc != 0 and verdict.startswith("OK"):       # said OK but exited non-zero: still a failure, say why
        text += f" (exit {rc})"
    return ok, text


def check_gate(only: list[str]) -> tuple[bool, str]:
    """Both gate modes: (both passed, the gate line)."""
    ok1, t1 = gate_mode(False, only)
    ok2, t2 = gate_mode(True, only)
    failed = [name for name, ok in (("numpy", ok1), ("no numpy", ok2)) if not ok]
    head = "PASS" if not failed else "FAIL (" + ", ".join(failed) + ")"
    return not failed, f"gate: {head} | numpy: {t1} | no numpy: {t2}"


def check_docs(base: str) -> tuple[bool, str]:
    """docs_check.py --base REF: (no missing lines or tokens, the docs line)."""
    rc, out = _run([sys.executable, str(DEV / "docs_check.py"), "--base", base], TOOL_TIMEOUT)
    if rc is None:
        return False, f"docs: FAIL | {out}"
    m = re.findall(r"^missing lines and tokens: (\d+)$", out, re.M)
    if not m:
        last = (out.strip().splitlines() or ["no output"])[-1]
        return False, f"docs: FAIL | no 'missing lines and tokens' line (exit {rc}: {last[:80]})"
    ok = rc == 0 and m[-1] == "0"
    text = f"docs: {'PASS' if ok else 'FAIL'} | missing lines and tokens: {m[-1]}"
    if rc != 0 and m[-1] == "0":
        text += f" (exit {rc})"
    return ok, text


def conflicted(out: str) -> list[str]:
    """File names from `git merge-tree --write-tree --name-only` output: the lines after the tree id, up to
    the blank line before the messages, each once."""
    names = []
    for ln in out.splitlines()[1:]:
        if not ln.strip():
            break
        if ln not in names:
            names.append(ln)
    return names


def check_merge(base: str) -> tuple[bool, str]:
    """git merge-tree against REF: (clean, the merge line naming any conflicted files)."""
    rc, out = _run(["git", "merge-tree", "--write-tree", "--name-only", "HEAD", base], TOOL_TIMEOUT)
    if rc is None:
        return False, f"merge: FAIL | git merge-tree {out}"
    if rc == 0:
        return True, f"merge: PASS | no conflicts with {base}"
    if rc == 1:
        names = conflicted(out) or ["(no file names given)"]
        return False, f"merge: FAIL | conflicts with {base}: " + ", ".join(names)
    last = (out.strip().splitlines() or ["no output"])[-1]
    return False, f"merge: FAIL | git merge-tree exit {rc}: {last[:CUT]}"


def main(argv=None) -> int:
    global VERBOSE
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default="origin/main", help="the branch the PR goes into (default origin/main)")
    ap.add_argument("--only", nargs="+", default=[], metavar="tests.mod",
                    help="passed to both gate runs: these modules in place of the gate list")
    ap.add_argument("--verbose", action="store_true", help="each tool's command and last lines, on stderr")
    a = ap.parse_args(argv)
    VERBOSE = a.verbose
    results = [check_gate(a.only), check_docs(a.base), check_merge(a.base)]
    for _, line in results:
        print(line)
    return 0 if all(ok for ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
