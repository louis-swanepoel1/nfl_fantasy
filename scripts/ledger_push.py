"""Record into the private prediction ledger and push, surviving a concurrent push (standard library).

    python3 scripts/ledger_push.py --dir ../ledger --message "Ledger update ..." [--remote URL] [--tries 5] \
        [--backoff 1] -- python scripts/ledger.py update data/ledger_board.json ../ledger

Two writers push the ledger's `ledger` branch (owner, 29 Dec 2026: "Two publishes (Recommended)"; 30 Dec 2026:
"Record them in the second build (Recommended)"): board.yml after the owner's board, others.yml after the other 11.
A week file is JSON, so a text rebase would conflict; a rejected push instead fetches the branch, resets to the
fetched head, carries back what the build itself wrote into the ledger folder (trade values, ADP history; a file the
other writer also changed keeps the other writer's copy, with a warning), re-runs the update command on top, commits
and pushes again, backing off 1, 2, 4, 8 s. Never a force push, never a `+` refspec.

LEDGER_TOKEN unset, the folder missing or no command: one `::warning::` line, nothing run, nothing pushed. Every git
and command output passes through `redact` (the token value and any x-access-token:...@ form become ***); the URL is
never printed. Exit 0 in every case short of a crash, so neither publish fails on the ledger (both steps are
continue-on-error as well).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_REPO = "louis-swanepoel1/nfl_fantasy_ledger"
BRANCH = "ledger"
GIT_TIMEOUT = 300
# Every command line the helper ran, redacted (tests read it: no --force, no + refspec, push count).
RAN: list[list[str]] = []


def redact(text: str, token: str = "") -> str:
    """The token value and every x-access-token:<anything>@ credential, as ***."""
    if not text:
        return text
    if token:
        text = text.replace(token, "***")
    return re.sub(r"x-access-token:[^@\s'\"]*@", "x-access-token:***@", text)


def warn(msg: str, token: str = "") -> None:
    print(f"::warning::{redact(msg, token)}", flush=True)


def _run(argv: list[str], cwd: Path | None, token: str, show: bool = True) -> subprocess.CompletedProcess:
    RAN.append([redact(a, token) for a in argv])
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        r = subprocess.CompletedProcess(argv, 127, b"", f"{type(e).__name__}: {e}".encode())
    if show:
        for stream, data in ((sys.stdout, r.stdout), (sys.stderr, r.stderr)):
            text = redact((data or b"").decode("utf-8", "replace"), token)
            if text:
                stream.write(text if text.endswith("\n") else text + "\n")
                stream.flush()
    return r


def _git(args: list[str], d: Path, token: str, show: bool = True) -> subprocess.CompletedProcess:
    return _run(["git", "-c", "http.https://github.com/.extraheader=", *args], d, token, show)


def _out(r: subprocess.CompletedProcess) -> str:
    return (r.stdout or b"").decode("utf-8", "replace").strip()


def _paths(text: str) -> list[str]:
    return [p for p in text.split("\0") if p]


def carried_files(d: Path, base: str | None, token: str) -> dict[str, bytes | None]:
    """What the build wrote into the ledger folder before the update command runs: {path: bytes, or None if
    deleted}, relative to the folder, so a retry can put it back after the reset."""
    _git(["add", "-A"], d, token, show=False)
    if base:
        names = _paths(_out(_git(["diff", "--cached", "--name-only", "--no-renames", "-z", base], d, token, False)))
    else:                                   # a new branch: everything in the folder is the build's
        names = _paths(_out(_git(["ls-files", "-z"], d, token, False)))
    out: dict[str, bytes | None] = {}
    for n in names:
        p = d / n
        out[n] = p.read_bytes() if p.is_file() else None
    return out


def restore(d: Path, carried: dict[str, bytes | None], upstream: set[str], token: str) -> None:
    for n, data in carried.items():
        if n in upstream:
            warn(f"ledger file {n} also changed by the other writer: its copy kept", token)
            continue
        p = d / n
        if data is None:
            if p.is_file():
                p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, cmd = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", required=True)
    ap.add_argument("--message", required=True)
    ap.add_argument("--remote", default="")
    ap.add_argument("--tries", type=int, default=5)
    ap.add_argument("--backoff", type=float, default=1.0, help="first wait in seconds, doubled each retry (0 in tests)")
    a = ap.parse_args(argv)

    token = os.environ.get("LEDGER_TOKEN", "")
    d = Path(a.dir)
    if not token:
        warn("prediction ledger not recorded (LEDGER_TOKEN secret missing)")
        return 0
    if not d.is_dir():
        warn(f"prediction ledger not recorded ({os.environ.get('LEDGER_UNRECORDED') or 'no ledger checkout'})", token)
        return 0
    if not cmd:
        warn("prediction ledger not recorded (no update command)", token)
        return 0
    remote = a.remote or f"https://x-access-token:{token}@github.com/{os.environ.get('LEDGER_REPO') or DEFAULT_REPO}.git"

    r = _git(["rev-parse", "-q", "--verify", "HEAD"], d, token, show=False)
    base = _out(r) if r.returncode == 0 else None
    carried = carried_files(d, base, token)
    tries = max(1, a.tries)
    committed = False                       # True: the local commit is still unpushed (the fetch failed); push it again
    for attempt in range(1, tries + 1):
        if not committed:
            u = _run(cmd, None, token)
            if u.returncode != 0:
                warn(f"prediction ledger not recorded (update command exited {u.returncode})", token)
                return 0
            _git(["add", "-A"], d, token, show=False)
            if _git(["diff", "--cached", "--quiet"], d, token, show=False).returncode == 0 and (
                    base is not None or attempt > 1):
                print("ledger: nothing new to record", flush=True)
                return 0
            c = _git(["commit", "-q", "-m", a.message], d, token)
            if c.returncode != 0:
                warn(f"prediction ledger not recorded (commit failed, exit {c.returncode})", token)
                return 0
        committed = False
        p = _git(["push", "-q", remote, f"{BRANCH}:{BRANCH}"], d, token)
        if p.returncode == 0:
            print(f"ledger: recorded (attempt {attempt} of {tries})", flush=True)
            return 0
        if attempt == tries:
            break
        print(f"ledger: push rejected (attempt {attempt} of {tries}); fetching and re-applying", flush=True)
        if a.backoff > 0:
            time.sleep(a.backoff * 2 ** (attempt - 1))
        f = _git(["fetch", "-q", remote, BRANCH], d, token)
        if f.returncode != 0:
            committed = True                # the next attempt pushes the same local commit again, no re-run
            continue
        _git(["reset", "-q", "--hard", "FETCH_HEAD"], d, token)
        _git(["clean", "-fdq"], d, token, show=False)
        if base:
            up = _out(_git(["diff", "--name-only", "--no-renames", "-z", base, "FETCH_HEAD"], d, token, False))
        else:
            up = _out(_git(["ls-tree", "-r", "--name-only", "-z", "FETCH_HEAD"], d, token, False))
        restore(d, carried, set(_paths(up)), token)
    warn(f"prediction ledger not recorded (push rejected {tries} times)", token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
