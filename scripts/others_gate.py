#!/usr/bin/env python3
"""The second publish's guard (standard library only): may .github/workflows/others.yml deploy?

Board parity round 2 (owner, 29 Dec 2026: "Two publishes (Recommended)"): after a board.yml run deploys the
owner's board, others.yml builds the 11 other boards and deploys the site a second time, with that run's owner
board unchanged. The second deploy must never replace a newer owner board and never make an owner deploy fail
(GitHub Pages takes one deployment at a time; actions/deploy-pages@v4 fails, without a retry, when another is in
progress: reports/board_parity.md 7.1). So it deploys only when:

- the triggering run's own `deploy` job succeeded (its owner board is the live one), and
- no newer board.yml run on main has started its `build` job (that run deploys a newer owner board, at least the
  length of a build job after now, and its own others run publishes the other boards). A newer run still in its
  gate or slot job, or queued, is waited for (WAIT_S); one that ended without building (gate stop, slot already
  built, failure) doesn't count.

Anything it can't read (API error, the run missing, the wait running out): no second deploy. The next build's
others publish; the owner's board is never at risk.

    python3 scripts/others_gate.py built  --run-id N           # GITHUB_OUTPUT built=true|false (owner's build ran)
    python3 scripts/others_gate.py deploy --run-id N [--wait S] # GITHUB_OUTPUT deploy=true|false
Env: GITHUB_TOKEN (actions: read), GITHUB_REPOSITORY.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request

API = "https://api.github.com"
WORKFLOW = "board.yml"
WAIT_S = 300          # a newer run's gate and slot jobs take about a minute
POLL_S = 20


def _jobs(jobs: list[dict]) -> dict[str, dict]:
    return {j.get("name"): j for j in jobs or []}


def _started(j: dict | None) -> bool:
    """A build or deploy job that is running or has succeeded (it will publish, or has published, an owner board)."""
    return bool(j) and (j.get("status") == "in_progress" or (j.get("status") == "completed"
                                                             and j.get("conclusion") == "success"))


def decide(mine_id: int, runs: list[dict], jobs_of) -> tuple[str, str]:
    """('deploy' | 'skip' | 'wait', why). runs: board.yml runs (API objects: id, run_number, status, head_branch,
    event); jobs_of(run_id) -> that run's jobs (name, status, conclusion). Never raises: a failure is 'skip'."""
    try:
        mine = next(r for r in runs if r["id"] == mine_id)
        dep = _jobs(jobs_of(mine_id)).get("deploy")
        if not dep or dep.get("status") != "completed" or dep.get("conclusion") != "success":
            return "skip", f"run {mine_id}: the owner's deploy didn't succeed, so its board isn't the live one"
        waiting = None
        for r in runs:
            if r["id"] == mine_id or r.get("head_branch") != "main" or r.get("event") == "pull_request":
                continue
            if int(r["run_number"]) <= int(mine["run_number"]):
                continue
            js = _jobs(jobs_of(r["id"]))
            if _started(js.get("build")) or _started(js.get("deploy")):
                return "skip", f"newer run {r['id']} builds or deployed a newer owner board; its others publish"
            if r.get("status") != "completed":
                waiting = f"newer run {r['id']} hasn't reached its build job yet"
        return ("wait", waiting) if waiting else ("deploy", "no newer owner board")
    except Exception as e:  # noqa: BLE001
        return "skip", f"unreadable ({type(e).__name__}: {e}): no second deploy"


def _get(path: str):
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json",
                                                      "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                                                      "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def _runs(repo: str, mine_id: int) -> list[dict]:
    runs = _get(f"/repos/{repo}/actions/workflows/{WORKFLOW}/runs?branch=main&per_page=30")["workflow_runs"]
    if not any(r["id"] == mine_id for r in runs):
        runs.append(_get(f"/repos/{repo}/actions/runs/{mine_id}"))
    return runs


def _jobs_of(repo: str):
    return lambda rid: _get(f"/repos/{repo}/actions/runs/{rid}/jobs?per_page=50")["jobs"]


def _output(key: str, value: bool) -> None:
    line = f"{key}={'true' if value else 'false'}"
    print(line)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(line + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("built", "deploy"))
    ap.add_argument("--run-id", type=int, required=True)
    ap.add_argument("--wait", type=float, default=WAIT_S)
    a = ap.parse_args(argv)
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if a.what == "built":
        try:
            b = _jobs(_jobs_of(repo)(a.run_id)).get("build") or {}
            ok = b.get("status") == "completed" and b.get("conclusion") == "success"
        except Exception as e:  # noqa: BLE001
            print(f"run {a.run_id}: jobs unreadable ({type(e).__name__}): nothing to build")
            ok = False
        _output("built", ok)
        return 0
    t_end = time.monotonic() + a.wait
    while True:
        try:
            got, why = decide(a.run_id, _runs(repo, a.run_id), _jobs_of(repo))
        except Exception as e:  # noqa: BLE001
            got, why = "skip", f"runs unreadable ({type(e).__name__}): no second deploy"
        print(f"{got}: {why}")
        if got != "wait":
            break
        if time.monotonic() + POLL_S > t_end:
            got = "skip"
            print("skip: the newer run didn't reach a decision in time; the next build's others publish")
            break
        time.sleep(POLL_S)
    _output("deploy", got == "deploy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
