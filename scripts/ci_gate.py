"""CI gate for team-news builds (standard library only; runs before the build job).

Inactives come out about 90 minutes before kickoff. A team-news build must start after
them and finish before kickoff. GitHub starts scheduled runs late (5-160 minutes in Nov
2026) and skips many, so each window has several crons, 15 minutes apart, and this gate
lets the first one that runs in time build and skips the rest:

- build only if some kickoff today has its inactives out (kickoff - 90 min, + 5 min slack)
  and is still LAST_START_MIN or more away (fast build ~4-7.5 min + deploy + margin);
- skip if a board build already started after the inactives of every such kickoff; a run
  counts only if its build job ran and succeeded or is still running (build_start), so a
  gate-stopped run, a run still waiting on its own gate or a failed build never closes a
  window;
- builds here take the fast path (FAST_BUILD=1: the weekly wrap comes from the cache).

The final-whistle build (owner, 16 Dec 2026: "wrap update needs to happen after the last game ended"):
once a week's last game is final (its last kickoff + gameclock.GAME_LENGTH), the first gated cron within
FINAL_WINDOW builds on the fast path, unless a counted build already started after that time. That build
rebuilds the Wrap's kept block from the final scores (wrap_live.refresh_frozen). Its crons follow Monday
night's game; any other gated cron in the window (and every regular build) also closes it.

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

from gameclock import GAME_LENGTH  # noqa: E402  (the one game clock: a game is final this long after kickoff)

INACTIVES_MIN = 90       # inactives published this long before kickoff
SLACK_MIN = 5            # ... give or take a few minutes
LAST_START_MIN = 13      # fast build 4-7.5 min (measured) + deploy ~0.5 + 5 margin
MIN_WINDOW_CRONS = 3     # window crons each kickoff needs between inactives and the last start
BUILD_JOB = "build"      # job names in board.yml (the jobs API's "name"): keep them in step
DEPLOY_JOB = "deploy"
RECENT = timedelta(hours=4)
FINAL_WINDOW = timedelta(hours=3)   # the final-whistle build: from the last game's final for this long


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


def decide_final(last_kickoffs: list[datetime], now: datetime, run_starts: list[datetime]) -> tuple[bool, str]:
    """(build?, reason) for the final-whistle build: a week's last game is final (last kickoff +
    GAME_LENGTH) within FINAL_WINDOW, and no counted build has started since it went final."""
    finals = sorted(k + GAME_LENGTH for k in last_kickoffs if k + GAME_LENGTH <= now <= k + GAME_LENGTH + FINAL_WINDOW)
    if not finals:
        return False, "no week's last game went final in the last few hours"
    done = [t for t in run_starts if t >= finals[-1]]
    if done:
        return False, f"a build started at {min(done):%H:%M} UTC, after the last game went final at {finals[-1]:%H:%M} UTC"
    return True, f"final-whistle build: the week's last game went final at {finals[-1]:%H:%M} UTC"


def decide_any(kickoffs: list[datetime], last_kickoffs: list[datetime], now: datetime,
               run_starts: list[datetime]) -> tuple[bool, str]:
    """The gate: a team-news build (decide) or the final-whistle build (decide_final)."""
    build, why = decide(kickoffs, now, run_starts)
    if build:
        return build, why
    fb, fwhy = decide_final(last_kickoffs, now, run_starts)
    return (True, fwhy) if fb else (False, f"{why}; {fwhy}")


def week_last_kickoffs(games: list[dict], kickoff) -> list[datetime]:
    """Each (season, week)'s last kickoff, from the schedule (no week is hard-coded)."""
    last: dict[tuple, datetime] = {}
    for g in games:
        k, ko = (str(g.get("season")), int(g["week"])), kickoff(g)
        last[k] = max(last.get(k, ko), ko)
    return sorted(last.values())


def _api(path: str) -> dict:
    req = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def _when(x: str | None) -> datetime | None:
    return datetime.fromisoformat(x.replace("Z", "+00:00")) if x else None


def build_start(jobs: list[dict]) -> datetime | None:
    """When this run's board build started, if it counts as a build: its build job ran and
    succeeded or is still running, and its deploy didn't fail. A run still queued or waiting
    on its own gate, a gate-stopped run (build job skipped) and a failed build don't count."""
    by = {j.get("name"): j for j in jobs}
    b = by.get(BUILD_JOB)
    if not b:
        return None
    if not (b.get("conclusion") == "success" or (b.get("status") == "in_progress" and not b.get("conclusion"))):
        return None
    d = by.get(DEPLOY_JOB)
    if d and d.get("conclusion") in ("failure", "cancelled", "timed_out"):
        return None
    return _when(b.get("started_at"))


def recent_runs(now: datetime) -> list[datetime]:
    """Start times of the builds that count (build_start) among this workflow's recent runs
    on main; pull requests and this run are left out."""
    me = os.environ.get("GITHUB_RUN_ID")
    runs = _api("actions/workflows/board.yml/runs?branch=main&per_page=20").get("workflow_runs", [])
    out = []
    for r in runs:
        if str(r.get("id")) == me or r.get("event") == "pull_request":
            continue
        t0 = _when(r.get("run_started_at")) or _when(r.get("created_at"))
        if not t0 or now - t0 >= RECENT:
            continue
        jobs = _api(f"actions/runs/{r['id']}/jobs?filter=latest&per_page=100").get("jobs", [])
        t = build_start(jobs)
        if t and now - t < RECENT:
            out.append(t)
    return out


def main() -> None:
    from sources import Fetcher, kickoff_utc
    now = datetime.now(timezone.utc)
    games = Fetcher().schedule_all()
    kos = [k for k in (kickoff_utc(g) for g in games) if abs(k - now) < timedelta(hours=6)]
    lasts = [k for k in week_last_kickoffs(games, kickoff_utc) if abs(k - now) < timedelta(days=2)]
    try:
        runs = recent_runs(now)
    except Exception as e:  # noqa: BLE001  (can't see other runs: build rather than miss the window)
        print(f"run list unavailable ({type(e).__name__}); building")
        runs = []
    build, why = decide_any(kos, lasts, now, runs)
    print(("BUILD: " if build else "SKIP: ") + why)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"build={'true' if build else 'false'}\nfast=true\n")


if __name__ == "__main__":
    main()
