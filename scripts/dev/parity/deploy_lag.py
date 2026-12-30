#!/usr/bin/env python3
"""deploy_lag.py: the owner's deploy, the others' end, their lag B and the concurrency hold, from a run's jobs JSON.

Board parity round 2 (registry reports/registry/board_parity.jsonl, primary two_publishes, conditions 1 and 2):

    gh api repos/<owner>/<repo>/actions/runs/<id>/jobs > board.json     # a board.yml run
    gh api repos/<owner>/<repo>/actions/runs/<oid>/jobs > others.json   # its others.yml run (main; optional)
    python3 scripts/dev/parity/deploy_lag.py board.json [--others others.json] \
        [--baseline scripts/dev/parity/inputs/actions_runs_2026-12-01_29.tar.xz]

- owner's deploy: the `deploy` job's end (a pull request has none: the `build` job's end);
- start to upload: the build job's start to its upload-pages-artifact step's end (registered condition 1: at most
  round 1's p90 for its class);
- others' end: `deploy-others` (main) or the `others / ...` jobs board.yml calls on a pull request; B = others' end -
  owner's deploy (condition 2: at most 10 min median);
- hold: the board.yml run's first job start to its last job end, the time it keeps the pages-<ref> group; the
  change is this run's hold less the same run without any others job, and against round 1's p90 for its class
  (condition 1: at most 60 s longer at p90).
Standard library only; reads the round 1 archive in place (tarfile), never unpacks it."""
from __future__ import annotations

import argparse
import json
import math
import tarfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASELINE = ROOT / "scripts" / "dev" / "parity" / "inputs" / "actions_runs_2026-12-01_29.tar.xz"
HOLD_MAX_S = 60          # registered: the pages-<ref> group held at most 60 s longer at p90
B_MAX_MIN = 10           # registered: others' lag B at most 10 minutes median
# Runner minutes one others.yml run takes, billed rounding per job (check 1 + others 8 + deploy-others 1); the PR's
# CI run measures the real figure (this script on its jobs JSON). tests/test_ci_gate.py BoardParity uses it.
OTHERS_RUN_MIN = 10
UPLOAD = "upload-pages-artifact"


def ts(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00")) if x else None


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def jobs_of(data) -> list[dict]:
    return data["jobs"] if isinstance(data, dict) else list(data)


def ran(j) -> bool:
    return j.get("conclusion") not in ("skipped", None) and j.get("started_at") and j.get("completed_at")


def hold_s(jobs, skip_others=False) -> float | None:
    js = [j for j in jobs if ran(j) and not (skip_others and is_others(j))]
    if not js:
        return None
    return (max(ts(j["completed_at"]) for j in js) - min(ts(j["started_at"]) for j in js)).total_seconds()


def is_others(j) -> bool:
    n = j.get("name") or ""
    return n.startswith("others") or n == "deploy-others" or n.startswith("others /")


def upload_s(jobs) -> float | None:
    b = next((j for j in jobs if j.get("name") == "build" and ran(j)), None)
    if not b:
        return None
    st = next((s for s in b.get("steps") or [] if UPLOAD in (s.get("name") or "") and s.get("completed_at")), None)
    return (ts(st["completed_at"]) - ts(b["started_at"])).total_seconds() if st else None


def owner_deploy(jobs):
    d = next((j for j in jobs if j.get("name") == "deploy" and j.get("conclusion") == "success"), None)
    if d:
        return ts(d["completed_at"]), "deploy job end"
    b = next((j for j in jobs if j.get("name") == "build" and j.get("conclusion") == "success"), None)
    return (ts(b["completed_at"]), "build job end (no deploy: pull request)") if b else (None, "no owner build")


def others_end(jobs):
    js = [j for j in jobs if is_others(j) and ran(j)]
    return max((ts(j["completed_at"]) for j in js), default=None)


def run_class(run: dict | None, jobs) -> str:
    ev = (run or {}).get("event") or ""
    if not ev:
        ev = "pull_request" if not any(j.get("name") == "deploy" and ran(j) for j in jobs) else "main"
    return "pull_request" if ev == "pull_request" else "main"


def baseline(path: Path = BASELINE) -> dict[str, dict[str, float | None]]:
    """Round 1's p90 hold and start-to-upload seconds by class (pull_request, main), over runs whose build ran."""
    events, holds, ups = {}, {"pull_request": [], "main": []}, {"pull_request": [], "main": []}
    with tarfile.open(path) as tf:
        members = tf.getmembers()
        for m in members:
            if m.name.endswith(".json") and "/runs_p" in m.name:
                for r in json.load(tf.extractfile(m))["workflow_runs"]:
                    events[r["id"]] = r["event"]
        for m in members:
            if "/jobs/" in m.name and m.name.endswith(".json"):
                rid = int(Path(m.name).stem)
                jobs = jobs_of(json.load(tf.extractfile(m)))
                if not any(j.get("name") == "build" and j.get("conclusion") == "success" for j in jobs):
                    continue
                c = "pull_request" if events.get(rid) == "pull_request" else "main"
                h, u = hold_s(jobs), upload_s(jobs)
                if h is not None:
                    holds[c].append(h)
                if u is not None:
                    ups[c].append(u)
    return {c: {"hold_p90": pct(holds[c], 0.9), "upload_p90": pct(ups[c], 0.9), "n": len(holds[c])} for c in holds}


def report(board_jobs, others_jobs=None, base=None, run=None) -> dict:
    jobs = jobs_of(board_jobs)
    ojobs = jobs_of(others_jobs) if others_jobs is not None else jobs
    dep, how = owner_deploy(jobs)
    end = others_end(ojobs)
    cls = run_class(run, jobs)
    h, h0 = hold_s(jobs), hold_s(jobs, skip_others=True)
    out = {"class": cls, "owner_deploy": dep.isoformat() if dep else None, "owner_deploy_from": how,
           "start_to_upload_s": upload_s(jobs), "others_end": end.isoformat() if end else None,
           "B_min": round((end - dep).total_seconds() / 60, 1) if (end and dep) else None,
           "hold_s": h, "hold_without_others_s": h0,
           "hold_change_s": (h - h0) if (h is not None and h0 is not None) else None}
    if base:
        b = base.get(cls) or {}
        out.update(baseline_hold_p90_s=b.get("hold_p90"), baseline_upload_p90_s=b.get("upload_p90"),
                   baseline_n=b.get("n"))
        out["upload_ok"] = None if out["start_to_upload_s"] is None or b.get("upload_p90") is None \
            else out["start_to_upload_s"] <= b["upload_p90"]
        out["hold_ok"] = None if out["hold_change_s"] is None else out["hold_change_s"] <= HOLD_MAX_S
    out["B_ok"] = None if out["B_min"] is None else out["B_min"] <= B_MAX_MIN
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", type=Path, help="a board.yml run's jobs JSON (gh api .../runs/<id>/jobs)")
    ap.add_argument("--others", type=Path, help="its others.yml run's jobs JSON (main)")
    ap.add_argument("--baseline", type=Path, default=BASELINE)
    a = ap.parse_args(argv)
    base = baseline(a.baseline) if a.baseline and a.baseline.exists() else None
    r = report(json.loads(a.jobs.read_text()), json.loads(a.others.read_text()) if a.others else None, base)
    def f(x, nd=0):
        return "-" if x is None else (f"{x:,.{nd}f}" if isinstance(x, (int, float)) else str(x))
    print(f"class {r['class']} | owner's deploy {f(r['owner_deploy'])} ({r['owner_deploy_from']}) | "
          f"start to upload {f(r['start_to_upload_s'])} s (round 1 p90 {f(r.get('baseline_upload_p90_s'))})")
    print(f"others' end {f(r['others_end'])} | B {f(r['B_min'], 1)} min (bar {B_MAX_MIN}) | "
          f"hold {f(r['hold_s'])} s, without others {f(r['hold_without_others_s'])} s, change "
          f"{f(r['hold_change_s'])} s (bar {HOLD_MAX_S}; round 1 p90 hold {f(r.get('baseline_hold_p90_s'))} s)")
    print("checks: " + json.dumps({k: r.get(k) for k in ("upload_ok", "hold_ok", "B_ok")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
