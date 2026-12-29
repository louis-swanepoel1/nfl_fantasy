"""On-time builds: the slot gate (standard library only; board.yml's `slot` job, before the build job).

Owner, option card 29 Dec 2026: "Start builds on time ourselves (Recommended)". GitHub started 33 of the last 35
regular ':10' builds over an hour late (median 5 h 13 min; scripts/dev/build_lag.py), so a free outside timer
(docs/timer_setup.md) calls the workflow dispatch API at each regular build time with input slot=<the cron's text>.
GitHub's own late cron for that slot then builds nothing; with no dispatch it still builds, so the site never
depends on the timer.

A slot is the exact text of a regular cron: a board.yml '- cron:' line starting with build_due.regular_prefix
(read from the gate's own condition, the one place the rule lives; today the five '10 ...' lines).

decide(slot, event, now, runs, me) -> (build, reason). F = the slot cron's latest firing at or before
now + TOLERANCE (a timer a little early still counts for today's firing). Skip when another board.yml run on main
(not this run, not a pull request), created at or after F - TOLERANCE, carries the same slot in its slot step's
name (SLOT_STEP_NAME: board.yml's slot job keeps no job name, ci_gate.BUILD_JOB / DEPLOY_JOB read job names) and
counts as a build by ci_gate.build_start (build job succeeded or still running, deploy not failed). Build
otherwise: none found, that run failed or was cancelled, another slot, one created before the firing (yesterday's),
and whenever a read fails (fail-open, a ::warning::). The same rule stops a second dispatch of the same slot (a
timer retry) and a dispatch after GitHub's cron already built it.

main(): SLOT_EVENT (github.event_name), SLOT (github.event.schedule or inputs.slot), SLOT_EXTRA (any other
dispatch input set), GITHUB_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID; writes build=true|false to $GITHUB_OUTPUT.
- a schedule run of a cron that isn't regular (team-news, final-whistle, new-ranks): build=true, no read (the
  gate job decides those);
- a dispatch whose slot isn't a regular cron, or that also sets fast/fallback/others: ::error:: and exit 1, before
  any build (a typo in the timer shows as a failed run; a slot run builds exactly like the slot's schedule run).

    python3 scripts/slot_gate.py
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_due  # noqa: E402  (crons, regular_prefix, firings: board.yml's schedule, read one way)
import ci_gate  # noqa: E402  (build_start: what counts as a build; _api: the Actions API)

TOLERANCE = timedelta(minutes=2)      # a dispatch this early still stands for the firing
LOOKBACK = timedelta(hours=48)        # every regular cron fires at least once in this span
SLOT_STEP_NAME = "Slot {}"            # board.yml's slot step `name:` (keep in step: tests.test_on_time_builds)
RUNS_PATH = "actions/workflows/board.yml/runs?branch=main&per_page=100"
JOBS_PATH = "actions/runs/{}/jobs?filter=latest&per_page=100"
MAX_RUNS = 60                         # job reads at most per decision (newest first)


def _when(x) -> datetime | None:
    if isinstance(x, datetime):
        return x.astimezone(timezone.utc)
    return datetime.fromisoformat(str(x).replace("Z", "+00:00")) if x else None


def regular_slots(text: str) -> list[str]:
    """The regular crons of a workflow file (build_due.crons starting with build_due.regular_prefix), in file order."""
    prefix = build_due.regular_prefix(text)
    return [c for c in build_due.crons(text) if c.startswith(prefix)]


def firing(slot: str, now: datetime) -> datetime | None:
    """The slot cron's latest firing at or before now + TOLERANCE (None if none in LOOKBACK)."""
    now = now.astimezone(timezone.utc)
    hits = build_due.firings(slot, now + TOLERANCE - LOOKBACK, now + TOLERANCE + timedelta(microseconds=1))
    return max(hits) if hits else None


def _jobs_of(run: dict) -> list[dict]:
    return run.get("jobs") or []


def decide(slot: str, event: str, now: datetime, runs: list[dict], me, jobs=None) -> tuple[bool, str]:
    """(build, reason) for a run of `slot` (the module docstring's rule). `runs`: the workflow's runs on main
    (Actions API dicts: id, event, created_at); `jobs(run)` reads a run's jobs (default run["jobs"]). Never
    raises: any failure builds (fail-open)."""
    jobs = jobs or _jobs_of
    try:
        f = firing(slot, now)
        if f is None:
            return True, f"no firing of {slot!r} in the last {LOOKBACK}: build"
        name, since = SLOT_STEP_NAME.format(slot), f - TOLERANCE
        seen = 0
        for r in runs:
            if str(r.get("id")) == str(me) or r.get("event") == "pull_request":
                continue
            created = _when(r.get("created_at"))
            if created is None or created < since:
                continue
            seen += 1
            if seen > MAX_RUNS:
                break
            js = jobs(r)
            if not any(s.get("name") == name for j in js for s in (j.get("steps") or ())):
                continue
            if ci_gate.build_start(js) is not None:
                return False, (f"skip: run {r.get('id')} ({r.get('event')}) already built slot {slot!r} "
                               f"for its {f:%a %H:%M} UTC firing")
        return True, f"build: no counted build of slot {slot!r} since its {f:%a %H:%M} UTC firing ({event})"
    except Exception as e:  # noqa: BLE001  (fail-open: the site never depends on the timer)
        return True, f"build (fail-open): runs unreadable ({type(e).__name__}: {e})"


def check(slot: str, text: str) -> None:
    """ValueError unless `slot` is one of the workflow's regular crons."""
    ok = regular_slots(text)
    if slot not in ok:
        raise ValueError(f"slot {slot!r} is not a regular cron of board.yml (one of: {', '.join(ok)})")


def _output(build: bool) -> None:
    out = os.environ.get("GITHUB_OUTPUT")
    line = f"build={'true' if build else 'false'}\n"
    if out:
        with open(out, "a") as fh:
            fh.write(line)
    print(line.strip())


def main(now: datetime | None = None, workflow_text: str | None = None, api=None) -> int:
    event = os.environ.get("SLOT_EVENT", "")
    slot = os.environ.get("SLOT", "").strip()
    extra = os.environ.get("SLOT_EXTRA", "").strip().lower() == "true"
    now = now or datetime.now(timezone.utc)
    api = api or ci_gate._api
    try:
        text = build_due.WORKFLOW.read_text() if workflow_text is None else workflow_text
        regular = regular_slots(text)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::slot gate: board.yml unreadable ({type(e).__name__}: {e}); building")
        _output(True)
        return 0
    if event == "workflow_dispatch":
        if slot not in regular:
            print(f"::error::slot {slot!r} is not a regular cron of board.yml (one of: {', '.join(regular)})")
            return 1
        if extra:
            print("::error::a slot dispatch takes no other input (fast, fallback, others): it builds exactly "
                  "like the slot's schedule run")
            return 1
    elif slot not in regular:
        print(f"cron {slot!r} is not a regular build: the gate job decides; build=true here")
        _output(True)
        return 0
    try:
        runs = api(RUNS_PATH).get("workflow_runs", [])
        build, reason = decide(slot, event, now, runs, os.environ.get("GITHUB_RUN_ID"),
                               jobs=lambda r: api(JOBS_PATH.format(r["id"])).get("jobs", []))
    except Exception as e:  # noqa: BLE001
        build, reason = True, f"build (fail-open): runs unreadable ({type(e).__name__}: {e})"
    if "fail-open" in reason:
        print(f"::warning::slot gate: {reason}")
    else:
        print(reason)
    _output(build)
    return 0


if __name__ == "__main__":
    sys.exit(main())
