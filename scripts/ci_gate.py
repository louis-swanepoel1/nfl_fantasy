"""CI gate for team-news builds (standard library only; runs before the build job).

Inactives come out about 90 minutes before kickoff. A team-news build must start after
them and finish before kickoff. GitHub starts scheduled runs late (5-160 minutes in Nov
2026) and skips many, so each window has several crons, 15 minutes apart, and this gate
lets the first one that runs in time build and skips the rest:

- build only if some kickoff today has its inactives out (kickoff - 90 min, + 5 min slack)
  and is still LAST_START_MIN or more away (fast build ~4-7.5 min + deploy + margin);
- skip if a board build already started after the inactives of every such kickoff;
- builds here take the fast path (FAST_BUILD=1: the weekly wrap comes from the cache).

Regular crons (minute 10) and pushes don't run this gate. Kickoffs come from the nflverse
schedule, so Saturday, Christmas and Thanksgiving games need no special handling here.

    python scripts/ci_gate.py   # writes build=true|false and fast=true|false to $GITHUB_OUTPUT
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

INACTIVES_MIN = 90       # inactives published this long before kickoff
SLACK_MIN = 5            # ... give or take a few minutes
LAST_START_MIN = 13      # fast build 4-7.5 min (measured) + deploy ~0.5 + 5 margin


def open_slots(kickoffs: list[datetime], now: datetime) -> list[datetime]:
    """Kickoffs whose inactives are out and that a build starting now still beats."""
    return sorted({k for k in kickoffs
                   if k - timedelta(minutes=INACTIVES_MIN - SLACK_MIN) <= now <= k - timedelta(minutes=LAST_START_MIN)})


def decide(kickoffs: list[datetime], now: datetime, run_starts: list[datetime]) -> tuple[bool, str]:
    """(build?, reason). run_starts: start times of other board runs that succeeded or are
    still going."""
    slots = open_slots(kickoffs, now)
    if not slots:
        return False, "no team-news window open (inactives not out, or too close to kickoff)"
    need = max(k - timedelta(minutes=INACTIVES_MIN) for k in slots)
    done = [t for t in run_starts if t >= need]
    if done:
        return False, f"a build started at {min(done):%H:%M} UTC, after the inactives for {slots[-1]:%H:%M} UTC"
    return True, "team-news build for kickoff " + ", ".join(f"{k:%H:%M}" for k in slots) + " UTC"


def _api(path: str) -> dict:
    req = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def _when(x: str | None) -> datetime | None:
    return datetime.fromisoformat(x.replace("Z", "+00:00")) if x else None


def recent_runs(now: datetime) -> list[datetime]:
    me = os.environ.get("GITHUB_RUN_ID")
    runs = _api("actions/workflows/board.yml/runs?branch=main&per_page=20").get("workflow_runs", [])
    out = []
    for r in runs:
        if str(r.get("id")) == me or r.get("event") == "pull_request":
            continue
        if r.get("status") in ("queued", "in_progress", "waiting", "pending") or r.get("conclusion") == "success":
            t = _when(r.get("run_started_at")) or _when(r.get("created_at"))
            if t and now - t < timedelta(hours=4):
                out.append(t)
    return out


def main() -> None:
    from sources import Fetcher, kickoff_utc
    now = datetime.now(timezone.utc)
    kos = [kickoff_utc(g) for g in Fetcher().schedule_all()]
    kos = [k for k in kos if abs(k - now) < timedelta(hours=6)]
    try:
        runs = recent_runs(now)
    except Exception as e:  # noqa: BLE001  (can't see other runs: build rather than miss the window)
        print(f"run list unavailable ({type(e).__name__}); building")
        runs = []
    build, why = decide(kos, now, runs)
    print(("BUILD: " if build else "SKIP: ") + why)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"build={'true' if build else 'false'}\nfast=true\n")


if __name__ == "__main__":
    main()
