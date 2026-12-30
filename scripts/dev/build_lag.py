"""How long a scheduled board takes to reach the page (build status round 2, part G; registry
reports/registry/build_status.jsonl, primary build_status_r2). Standard library; gh api REST through subprocess,
every response cached so a re-run costs nothing.

For each scheduled board.yml run of the last DAYS days whose deploy job succeeded:
- regular: the gate job was skipped (the cron starts with build_due.regular_prefix(board.yml));
  its firing = the latest firing at or before run_started_at of those crons (build_due.firings);
  d = run start - firing, D = deploy completed_at - run start, lag = d + D (the old board's due time to the
  new board being live: what the page sees);
- on time: d <= ON_TIME_MIN (60 min, a registered judgment cut; later is the late build the owner counts as
  behind);
- gated: the gate job succeeded and the build ran (only D is reported).
Rule (registered): BUILD_OK_H = the largest lag among on-time regular runs, rounded UP to the next 0.25 h.
Guards: fewer than MIN_RUNS on-time regular runs, or gh failing -> None (the page keeps 1 h); above MAX_OK_H
-> reported, not applied.

    python3 scripts/dev/build_lag.py [--days 14] [--cache DIR] [--json]
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import build_due  # noqa: E402

REPO = "louis-swanepoel1/nfl_fantasy"
ON_TIME_MIN = 60
MIN_RUNS = 10
# The regular builds that also rebuilt the other boards before board parity round 2 (December 2026 history; since
# then every build does, through .github/workflows/others.yml).
OTHERS_CRONS_BEFORE_PARITY = ("10 4 * * *", "10 16 * * 3")
MAX_OK_H = 3.0
STEP_H = 0.25


def _t(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def gh(path: str, cache: Path) -> dict:
    """gh api REST, cached under `cache` by path."""
    f = cache / (path.replace("/", "_").replace("?", "_").replace("&", "_").replace("=", "_") + ".json")
    if f.exists():
        return json.loads(f.read_text())
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout
    cache.mkdir(parents=True, exist_ok=True)
    f.write_text(out)
    return json.loads(out)


def fetch(days: int, cache: Path, today: datetime | None = None) -> tuple[list[dict], dict]:
    """(scheduled runs created in the last `days` days, {run id: jobs})."""
    since = ((today or datetime.now(timezone.utc)) - timedelta(days=days)).strftime("%Y-%m-%d")
    runs, page = [], 1
    while True:
        r = gh(f"repos/{REPO}/actions/workflows/board.yml/runs?event=schedule&per_page=100"
               f"&created=>={since}&page={page}", cache)
        runs += r.get("workflow_runs", [])
        if len(r.get("workflow_runs", [])) < 100:
            break
        page += 1
    jobs = {}
    for run in runs:
        if run.get("status") == "completed":
            jobs[run["id"]] = gh(f"repos/{REPO}/actions/runs/{run['id']}/jobs?per_page=100", cache).get("jobs", [])
    return runs, jobs


def regular_firing(start: datetime, regular: list[str]) -> tuple[datetime, str] | None:
    """The latest firing at or before `start` of the regular crons, and its cron."""
    best = None
    for c in regular:
        for t in build_due.firings(c, start - timedelta(hours=48), start + timedelta(microseconds=1)):
            if best is None or t > best[0]:
                best = (t, c)
    return best


def analyse(runs: list[dict], jobs: dict, workflow_text: str) -> list[dict]:
    """One row per run whose deploy succeeded: kind (regular / gated), d, D, lag in minutes, on_time, others."""
    prefix = build_due.regular_prefix(workflow_text)
    regular = [c for c in build_due.crons(workflow_text) if c.startswith(prefix)]
    rows = []
    for run in runs:
        js = {j["name"]: j for j in jobs.get(run["id"], [])}
        dep, gate = js.get("deploy"), js.get("gate")
        if not dep or dep.get("conclusion") != "success" or not gate:
            continue
        start = _t(run["run_started_at"])
        D = (_t(dep["completed_at"]) - start).total_seconds() / 60
        row = {"id": run["id"], "start": run["run_started_at"], "D": D}
        if gate.get("conclusion") == "skipped":
            fire = regular_firing(start, regular)
            if fire is None:
                continue
            d = (start - fire[0]).total_seconds() / 60
            row.update(kind="regular", cron=fire[1], firing=build_due.iso(fire[0]), d=d, lag=d + D,
                       on_time=d <= ON_TIME_MIN, others=fire[1] in OTHERS_CRONS_BEFORE_PARITY)
        elif gate.get("conclusion") == "success" and js.get("build", {}).get("conclusion") == "success":
            row.update(kind="gated")
        else:
            continue
        rows.append(row)
    return rows


def pct(xs: list[float], q: float) -> float | None:
    """Nearest-rank percentile (q in (0, 1])."""
    if not xs:
        return None
    s = sorted(xs)
    return s[max(0, math.ceil(q * len(s)) - 1)]


def up(minutes: float) -> float:
    """Minutes to hours, rounded UP to the next STEP_H."""
    return math.ceil(round(minutes / 60 / STEP_H, 9)) * STEP_H


def stats(xs: list[float]) -> dict:
    return {"n": len(xs), "p50": pct(xs, 0.5), "p90": pct(xs, 0.9), "max": max(xs) if xs else None}


def summarise(rows: list[dict]) -> dict:
    reg = [r for r in rows if r["kind"] == "regular"]
    on = [r for r in reg if r["on_time"]]
    oth = [r for r in on if r["others"]]
    late = [r for r in reg if not r["on_time"]]
    gated = [r for r in rows if r["kind"] == "gated"]
    out = {
        "regular": {k: stats([r[k] for r in reg]) for k in ("d", "D", "lag")},
        "regular_others": {k: stats([r[k] for r in reg if r["others"]]) for k in ("d", "D", "lag")},
        "on_time": {k: stats([r[k] for r in on]) for k in ("d", "D", "lag")},
        "others": {k: stats([r[k] for r in oth]) for k in ("d", "D", "lag")},
        "gated_D": stats([r["D"] for r in gated]),
        "late": {"n": len(late), "d": sorted(round(r["d"]) for r in late)},
        "dates": [min((r["start"] for r in rows), default=None), max((r["start"] for r in rows), default=None)],
    }
    value = up(max(r["lag"] for r in on)) if on else None
    if len(on) < MIN_RUNS:
        out["guard"] = f"only {len(on)} on-time regular runs (< {MIN_RUNS}): BUILD_OK_H stays 1"
    elif value > MAX_OK_H:
        out["guard"] = f"rule gives {value} h (> {MAX_OK_H}): BUILD_OK_H stays 1, numbers to the PM"
    out["value_h"] = value
    out["apply"] = "guard" not in out
    out["orange_at_value"] = sum(r["lag"] > value * 60 for r in on) if value is not None else None
    out["build_status_r2_p95"] = up(pct([r["lag"] for r in reg], 0.95)) if reg else None
    out["build_status_r2_keep_1h"] = sum(r["lag"] > 60 for r in on)
    out["regular_lag_over"] = {"1h": sum(r["lag"] > 60 for r in reg), "6h": sum(r["lag"] > 360 for r in reg)}
    return out


def table(s: dict) -> str:
    def f(x):
        return "-" if x is None else f"{x:.0f}"
    lines = [f"Runs {s['dates'][0]} to {s['dates'][1]} (UTC); minutes", "group                   n   p50   p90   max"]
    for name, grp in (("all regular", s["regular"]), ("  of which others", s["regular_others"]),
                      ("on-time regular", s["on_time"]), ("  of which others", s["others"])):
        for k in ("d", "D", "lag"):
            g = grp[k]
            lines.append(f"{name + ' ' + k:<22}{g['n']:>3}{f(g['p50']):>6}{f(g['p90']):>6}{f(g['max']):>6}")
    g = s["gated_D"]
    lines.append(f"{'gated built D':<22}{g['n']:>3}{f(g['p50']):>6}{f(g['p90']):>6}{f(g['max']):>6}")
    lines.append(f"late regular runs (d > {ON_TIME_MIN} min): {s['late']['n']}, d = {s['late']['d']}")
    lines.append(f"regular runs with lag over 1 h: {s['regular_lag_over']['1h']}, over 6 h: {s['regular_lag_over']['6h']}")
    lines.append(f"rule: BUILD_OK_H = {s['value_h']} h; on-time runs orange at it: {s['orange_at_value']}; "
                 f"apply: {s['apply']}{' (' + s['guard'] + ')' if 'guard' in s else ''}")
    lines.append(f"diagnostics: build_status_r2_p95 = {s['build_status_r2_p95']} h; "
                 f"build_status_r2_keep_1h = {s['build_status_r2_keep_1h']} on-time runs orange at 1 h")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "build_lag_cache")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        runs, jobs = fetch(a.days, a.cache)
    except (subprocess.CalledProcessError, OSError, ValueError) as e:
        print(f"gh api unavailable ({type(e).__name__}): BUILD_OK_H stays 1")
        return 1
    s = summarise(analyse(runs, jobs, build_due.WORKFLOW.read_text()))
    print(json.dumps(s, indent=1) if a.json else table(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
