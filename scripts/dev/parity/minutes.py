"""Board parity, round 1, task 2: build times, cron delay and Actions minutes of board.yml, from saved API output.

Research tool (standard library). Reads a directory of saved GitHub REST output and prints every number section 2 of
reports/board_parity.md uses; it fetches nothing and changes nothing.

    python3 scripts/dev/parity/minutes.py DIR [--json OUT.json]

DIR holds:
  runs_p*.json      GET repos/{o}/{r}/actions/workflows/board.yml/runs?per_page=100&page=N&created=>=2026-12-01
  jobs/{run}.json   GET repos/{o}/{r}/actions/runs/{run}/jobs?per_page=100
  logs/{run}_{gate|build}.txt   the job log's lines that matter (GATE_SCHEDULE, the gate's BUILD/SKIP line,
                    FAST_BUILD, OTHER_TEAMS_BUDGET, "wrote data/board.json ...", "other teams: ...")
  timing/{run}.json GET repos/{o}/{r}/actions/runs/{run}/timing (billable ms)
  local_fast.log    optional: one local FAST_BUILD=1 build with --others-budget 600 (a PARITY_STATUS json line)

The cron simulation is the one tests/test_ci_gate.py's test_new_crons_fit_the_minutes uses (firings, wf_crons,
month_stops, BOARD_YML_MINUTES): nothing is counted by hand.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import tests.test_ci_gate as G  # noqa: E402  (firings, wf_crons, month_stops, BOARD_YML_MINUTES, WF_ROWS)
import ci_gate  # noqa: E402

UTC = timezone.utc
TOLERANCE_S = 60            # registered: p90 of A at most 60 s (fast and full)
LAST_CRON_MIN = 22          # registered: the latest team-news cron of a window is kickoff - 22 min
B_MAX_MIN = 10              # registered: a diagnostic needs B at most 10 minutes
BUDGET = 2000               # CLAUDE.md: Actions minutes a month (private-repository allowance)
OTHERS_CRONS = ("10 4 * * *", "10 16 * * 3")     # board.yml: the regular builds that build the other boards today
STEPS = {"tests": "Offline tests (gate)", "board": "Build data/board.json", "smoke": "Browser smoke test (gate)"}
TEAMS = 11
MONTHS = ((2026, 9), (2026, 10), (2026, 11), (2026, 12), (2027, 1))


def ts(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00")) if x else None


def pct(xs, q):
    """Quantile by linear interpolation (q in 0..1); None when empty."""
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    i = (len(xs) - 1) * q
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def stat(xs):
    xs = [x for x in xs if x is not None]
    return {"n": len(xs), "med": pct(xs, 0.5), "p90": pct(xs, 0.9), "max": max(xs) if xs else None}


def job_s(j):
    a, b = ts(j.get("started_at")), ts(j.get("completed_at"))
    if j.get("conclusion") in (None, "skipped") or not a or not b or b < a:
        return None
    return (b - a).total_seconds()


def step_s(j, name):
    for s in j.get("steps") or []:
        if s["name"] == name and s.get("conclusion") == "success":
            a, b = ts(s.get("started_at")), ts(s.get("completed_at"))
            return (b - a).total_seconds() if a and b else None
    return None


def read_log(d: Path, run: int, job: str) -> list[str]:
    p = d / "logs" / f"{run}_{job}.txt"
    return p.read_text(errors="replace").splitlines() if p.exists() else []


def parse_build_log(lines):
    out = {}
    for ln in lines:
        m = re.search(r"FAST_BUILD: (\d)", ln)
        if m and "fast" not in out:
            out["fast"] = m.group(1) == "1"         # the job's env: the first FAST_BUILD line (the tests step sets 0)
        m = re.search(r"OTHER_TEAMS_BUDGET: (\d+)", ln)
        if m:
            out["budget_env"] = int(m.group(1))
        m = re.search(r"wrote data/board\.json: .*\(data (\d+)s, owner's board (\d+)s\)", ln)
        if m:
            out["data_s"], out["owner_s"] = int(m.group(1)), int(m.group(2))
        m = re.search(r"other teams: (\d+) of (\d+) built in (\d+)s \(budget (\d+)s\); (\d+) kept", ln)
        if m:
            out.update(built=int(m.group(1)), of=int(m.group(2)), others_s=int(m.group(3)),
                       budget=int(m.group(4)), kept=int(m.group(5)))
        if "not built" in ln or "other teams' boards skipped" in ln:
            out["trouble"] = out.get("trouble", 0) + 1
    return out


def parse_gate_log(lines):
    out = {}
    for ln in lines:
        m = re.search(r"GATE_SCHEDULE: (.+)$", ln)
        if m:
            out["cron"] = m.group(1).strip()
        m = re.search(r"Z (BUILD|SKIP): (.*)$", ln)
        if m:
            out["decision"], out["why"] = m.group(1), m.group(2)
    return out


def last_firing(crons, t):
    """The latest scheduled firing of any of `crons` at or before t (looking back 3 days)."""
    best = None
    for c in crons:
        f = G.firings(c, t - timedelta(days=3), t + timedelta(seconds=1))
        if f and (best is None or f[-1] > best):
            best = f[-1]
    return best


def load(d: Path):
    runs = {}
    for f in sorted(glob.glob(str(d / "runs_p*.json"))):
        for r in json.loads(Path(f).read_text())["workflow_runs"]:
            runs[r["id"]] = r
    rows = []
    regular = [c for c, gated in G.wf_crons() if not gated]
    for rid, r in sorted(runs.items()):
        jp = d / "jobs" / f"{rid}.json"
        jobs = {j["name"]: j for j in (json.loads(jp.read_text())["jobs"] if jp.exists() else [])}
        row = {"id": rid, "event": r["event"], "main": r["head_branch"] == "main", "status": r["status"],
               "conclusion": r["conclusion"], "start": ts(r["run_started_at"]), "created": ts(r["created_at"])}
        gate, build, deploy = jobs.get("gate"), jobs.get("build"), jobs.get("deploy")
        row["gate_s"] = job_s(gate) if gate else None
        row["build_s"] = job_s(build) if build else None
        row["deploy_s"] = job_s(deploy) if deploy else None
        for k, name in STEPS.items():
            row[k + "_s"] = step_s(build, name) if build else None
        if row["build_s"] is not None and all(row[k + "_s"] is not None for k in STEPS):
            row["setup_s"] = row["build_s"] - sum(row[k + "_s"] for k in STEPS)
        row["deployed"] = bool(deploy and deploy.get("conclusion") == "success")
        row["to_deploy_s"] = ((ts(deploy["completed_at"]) - row["start"]).total_seconds()
                              if row["deployed"] else None)
        row["build_ok"] = bool(build and build.get("conclusion") == "success")
        # billable-equivalent minutes: every job that ran, rounded up to a minute (GitHub's rule for billed minutes)
        row["minutes"] = sum(math.ceil(s / 60) for s in (job_s(j) for j in jobs.values()) if s)
        row["log"] = parse_build_log(read_log(d, rid, "build"))
        row["gate"] = parse_gate_log(read_log(d, rid, "gate"))
        ran_gate = bool(gate and gate.get("conclusion") in ("success", "failure"))
        ran_build = bool(build and build.get("conclusion") in ("success", "failure"))
        if not jobs:
            cls = "no jobs (cancelled before start)"
        elif r["event"] == "pull_request":
            cls = "pull request"
        elif r["event"] == "push":
            cls = "push to main (full + others)" if row["main"] else "push (other branch)"
        elif r["event"] == "workflow_dispatch" and not (ran_gate and ran_build):
            cls = "manual run (full, or stopped in the gate)"
        elif not ran_gate:
            cls = "regular full + others" if row["log"].get("budget_env", row["log"].get("budget")) else \
                "regular full, owner only"
        elif not ran_build:
            cls = "gate stop"
        else:
            why = row["gate"].get("why", "")
            cls = ("fast team-news" if "team-news" in why else "fast final-whistle" if "final-whistle" in why
                   else "new-ranks full")
            row["dispatched"] = r["event"] == "workflow_dispatch"   # the fallback dispatch runs the same gate and build
            # team-news: the kickoff the gate named, and how long before it the deploy finished (negative: after it)
            m = re.search(r"for kickoff (\d\d):(\d\d)", why)
            dj = ts(deploy["completed_at"]) if row["deployed"] else None
            if cls == "fast team-news" and m and dj:
                k = row["start"].replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
                k += timedelta(days=1) if k < row["start"] else timedelta(0)
                row["kickoff_margin_s"] = (k - dj).total_seconds()
                row["start_before_kickoff_s"] = (k - row["start"]).total_seconds()
        row["cls"] = cls
        # cron delay: scheduled firing -> run start. The run does not say which firing made it; the latest firing
        # at or before the start is used, so a delay longer than the gap to the next cron is under-counted.
        if r["event"] == "schedule":
            crons = [row["gate"]["cron"]] if row["gate"].get("cron") else (regular if not ran_gate else [])
            try:
                fire = last_firing(crons, row["start"]) if crons else None
            except AssertionError:
                fire = None
            row["fired"] = fire
            row["delay_s"] = (row["start"] - fire).total_seconds() if fire else None
        rows.append(row)
    return rows


def by_class(rows):
    out = {}
    groups = defaultdict(list)
    for r in rows:
        groups[r["cls"]].append(r)
    for cls, rs in groups.items():
        ok = [r for r in rs if r["build_ok"] or cls == "gate stop"]
        dep = [r for r in rs if r["deployed"]]
        out[cls] = {
            "dispatched": sum(bool(r.get("dispatched")) for r in rs),
            "kickoff_margin_s": stat([r.get("kickoff_margin_s") for r in rs]),
            "kickoff_margin_p10_s": pct([r.get("kickoff_margin_s") for r in rs], 0.1),
            "before_kickoff": sum(1 for r in rs if (r.get("kickoff_margin_s") or -1) > 0),
            "start_before_kickoff_s": stat([r.get("start_before_kickoff_s") for r in rs]),
            "runs": len(rs), "build_ok": sum(r["build_ok"] for r in rs), "deployed": len(dep),
            "gate_s": stat([r["gate_s"] for r in rs]), "build_s": stat([r["build_s"] for r in ok]),
            "tests_s": stat([r["tests_s"] for r in ok]), "board_s": stat([r["board_s"] for r in ok]),
            "smoke_s": stat([r["smoke_s"] for r in ok]), "setup_s": stat([r.get("setup_s") for r in ok]),
            "deploy_s": stat([r["deploy_s"] for r in dep]),
            "to_deploy_s": stat([r["to_deploy_s"] for r in dep]),
            "minutes": stat([r["minutes"] for r in rs if r["minutes"]]),
            "minutes_sum": sum(r["minutes"] for r in rs),
            "data_s": stat([r["log"].get("data_s") for r in ok]), "owner_s": stat([r["log"].get("owner_s") for r in ok]),
            "others_s": stat([r["log"].get("others_s") for r in ok if r["log"].get("budget")]),
        }
    return out


def others(rows):
    """Seconds for the 11 other boards on CI builds that had a budget (main, not pull requests)."""
    rs = [r for r in rows if r["main"] and r["event"] != "pull_request" and r["build_ok"] and r["log"].get("budget")]
    full = [r for r in rs if r["log"].get("built") == r["log"].get("of") == TEAMS]
    weeks = defaultdict(list)
    for r in full:
        weeks[f"{r['start'].isocalendar()[1]:02d}"].append(r["log"]["others_s"])
    s = stat([r["log"]["others_s"] for r in full])
    return {"runs_with_budget": len(rs), "all_11": len(full), "short": len(rs) - len(full),
            "trouble_lines": sum(r["log"].get("trouble", 0) for r in rs),
            "over_budget_600": sum(r["log"]["others_s"] > 600 for r in rs),
            "total_s": s, "per_team_s": {k: (v / TEAMS if isinstance(v, (int, float)) and k != "n" else v)
                                          for k, v in s.items()},
            "owner_s": stat([r["log"].get("owner_s") for r in full]),
            "by_iso_week": {w: stat(v) for w, v in sorted(weeks.items())},
            "ids": [min(r["id"] for r in rs), max(r["id"] for r in rs)] if rs else None}


def cron_delay(rows, t0, t1):
    sched = [r for r in rows if r["event"] == "schedule"]
    reg = [r["delay_s"] for r in sched if r["cls"].startswith("regular") and r.get("delay_s") is not None]
    gat = [r["delay_s"] for r in sched if r["gate"].get("cron") and r.get("delay_s") is not None]
    fired = {"regular": 0, "gated": 0, "ranks": 0}
    for c, gated in G.wf_crons():
        fired["gated" if gated else "regular"] += len(G.firings(c, t0, t1))
    for c in ci_gate.RANKS_CRONS:
        fired["ranks"] += len(G.firings(c, t0, t1))
    seen_reg = sum(1 for r in sched if r["cls"].startswith("regular"))
    seen_gated = sum(1 for r in sched if r["cls"] in ("gate stop", "fast team-news", "fast final-whistle",
                                                      "new-ranks full"))
    worst = max((r for r in sched if r.get("delay_s") is not None and r["cls"].startswith("regular")),
                key=lambda r: r["delay_s"], default=None)
    return {"regular": stat(reg), "gated": stat(gat), "scheduled": fired, "ran": {"regular": seen_reg,
            "gated_and_ranks": seen_gated, "no_jobs": sum(1 for r in sched if r["cls"].startswith("no jobs"))},
            "regular_over_1h": sum(x > 3600 for x in reg), "regular_over_4h": sum(x > 4 * 3600 for x in reg),
            "worst_regular": ({"id": worst["id"], "fired": worst["fired"].isoformat(), "start": worst["start"].isoformat(),
                               "delay_s": worst["delay_s"]} if worst else None)}


def local_fast(d: Path):
    p = d / "local_fast.log"
    if not p.exists():
        return None
    out = {}
    for ln in p.read_text(errors="replace").splitlines():
        if ln.startswith("PARITY_STATUS "):
            st = json.loads(ln[len("PARITY_STATUS "):])
            secs = [t.get("seconds") for t in st["teams"].values() if t.get("built")]
            out.update(total_s=st["total_s"], built=len(secs), of=len(st["teams"]), per_team=stat(secs),
                       not_built=[t.get("reason") for t in st["teams"].values() if not t.get("built")])
        m = re.search(r"wrote .*\(data (\d+)s, owner's board (\d+)s\)", ln)
        if m:
            out["data_s"], out["owner_s"] = int(m.group(1)), int(m.group(2))
    return out or None


def month_counts(rows, t0, t1):
    """Per month of the season: today's simulated minutes (the test's figures), and the builds that would gain
    the other boards: regular owner-only firings (exact, from the crons) and gated builds (December's measured
    rate per day, scaled to other months by their gated cron firings: an estimate)."""
    stops = {tag: G.month_stops([(c, True) for c, rest in G.WF_ROWS() if tag in rest])
             for tag in ("long", "wait-out", "per game")}
    today = {m: G.BOARD_YML_MINUTES[m] + sum(stops[t][m] for t in stops) for m in G.BOARD_YML_MINUTES}
    days = (t1 - t0).total_seconds() / 86400
    fast_seen = sum(1 for r in rows if r["cls"] in ("fast team-news", "fast final-whistle") and r["build_ok"])
    ranks_seen = sum(1 for r in rows if r["cls"] == "new-ranks full" and r["build_ok"])
    gated = [c for c, g in G.wf_crons() if g]
    dec_gated = sum(len(G.firings(c, datetime(2026, 12, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC))) for c in gated)
    out = {}
    for y, m in MONTHS:
        a, b = datetime(y, m, 1, tzinfo=UTC), datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=UTC)
        name = f"{a:%b}"
        reg_all = sum(len(G.firings(c, a, b)) for c, g in G.wf_crons() if not g)
        reg_with = sum(len(G.firings(c, a, b)) for c in OTHERS_CRONS)
        g_fir = sum(len(G.firings(c, a, b)) for c in gated)
        scale = (g_fir / dec_gated) if dec_gated else 0
        out[name] = {"today_min": today[name], "regular_owner_only": reg_all - reg_with, "regular_with_others": reg_with,
                     "fast_builds": fast_seen / days * 31 * scale, "ranks_builds": ranks_seen / days * 31 * scale,
                     "gated_firings": g_fir}
    return out, {"fast_seen": fast_seen, "ranks_seen": ranks_seen, "days": days}


def variants(cls, oth, loc, months, delay, measured_31d=0):
    full_a = oth["total_s"]                                    # CI, full builds, all 11 built
    # Fast path: never run in CI. One local timing (n = 1) where there is one; the PASS rule reads the larger of
    # it and the CI full-build p90 (the registered upper bound), so a single quick local run can't pass the bar.
    fast_local = (loc or {}).get("total_s")
    fast_med = fast_local if fast_local is not None else full_a["med"]
    fast_p90 = max(x for x in (fast_local, full_a["p90"]) if x is not None)
    fast_basis = ("local n=1 %.0f s (4 shared CPUs); p90 = max(local, CI full-build p90)" % fast_local
                  if fast_local is not None else "CI full-build seconds as an upper bound (no local timing)")
    tn = cls.get("fast team-news", {})
    dep = stat([])
    for c in cls.values():
        if c["deploy_s"]["n"] > dep["n"]:
            dep = c["deploy_s"]
    dep_all_med = cls.get("push to main (full + others)", {}).get("deploy_s", dep)["med"] or 0
    fast_setup = (tn.get("setup_s") or {}).get("med") or 0
    fast_data = (tn.get("data_s") or {}).get("med") or 0
    full_data = (cls.get("regular full, owner only", {}).get("data_s") or {}).get("med") or 0
    full_setup = (cls.get("regular full, owner only", {}).get("setup_s") or {}).get("med") or 0
    tn_p90 = (tn.get("to_deploy_s") or {}).get("p90")

    def margin(extra):          # condition (2): cron at kickoff - 22 min, p90 run-start-to-deploy + extra, in seconds
        return None if tn_p90 is None else LAST_CRON_MIN * 60 - (tn_p90 + extra)

    def c_extra(full_s, fast_s, per_build_min=0.0):
        """Minutes a month the variant adds: seconds / 60 on each build that gains the others (expected value of
        the round-up), plus whole extra minutes per build (a second job or deploy)."""
        out = {}
        for m, k in months.items():
            n_full = k["regular_owner_only"] + k["ranks_builds"]
            n_fast = k["fast_builds"]
            out[m] = n_full * (full_s / 60 + per_build_min) + n_fast * (fast_s / 60 + per_build_min) \
                + k["regular_with_others"] * per_build_min
        return out

    def month_tot(extra):
        tot = {m: months[m]["today_min"] + extra[m] for m in months}
        worst = max(tot, key=tot.get)
        meas.append(round(measured_31d + extra["Dec"]))
        return round(tot["Dec"]), round(tot[worst]), worst, {m: round(v) for m, v in extra.items()}

    v, meas = {}, []
    # PRIMARY: same job, one deploy at the end: the owner's board waits for all 11.
    ex = c_extra(full_a["med"], fast_med)
    dec, worst, wm, exm = month_tot(ex)
    v["all_every_build_one_job"] = {
        "A_full_med_s": full_a["med"], "A_full_p90_s": full_a["p90"], "A_fast_med_s": fast_med, "A_fast_p90_s": fast_p90,
        "A_fast_basis": fast_basis, "B_max_min": 0.0, "kickoff_margin_s": margin(fast_p90),
        "C_dec": dec, "C_worst": worst, "C_worst_month": wm, "C_extra": exm, "estimated": fast_local is None,
        "every_board_every_build": True}
    # two_deploys: owner deployed as today, then the others and a second deploy from the same job.
    b2 = (fast_p90 + dep["p90"]) / 60 if dep["p90"] is not None else None
    ex = c_extra(full_a["med"] + dep_all_med, fast_med + dep_all_med)
    dec, worst, wm, exm = month_tot(ex)
    v["two_deploys"] = {
        "A_full_med_s": 0, "A_full_p90_s": 0, "A_fast_med_s": 0, "A_fast_p90_s": 0,
        "A_fast_basis": "0 by construction: the owner's deploy is today's",
        "B_max_min": max(b2 or 0, (full_a["p90"] + (dep["p90"] or 0)) / 60), "kickoff_margin_s": margin(0),
        "C_dec": dec, "C_worst": worst, "C_worst_month": wm, "C_extra": exm, "estimated": True,
        "every_board_every_build": True}
    # second_job: a new job after the build rebuilds the shared state from the saved cache, then the others, then deploys.
    job_full = full_setup + full_data + full_a["med"]
    job_fast = fast_setup + fast_data + fast_med
    b3 = max(full_setup + full_data + full_a["p90"], fast_setup + fast_data + fast_p90) + (dep["p90"] or 0)
    ex = c_extra(job_full, job_fast, per_build_min=1.5)         # + the job's round-up (~0.5) and a second deploy job (1)
    dec, worst, wm, exm = month_tot(ex)
    v["second_job"] = {
        "A_full_med_s": 0, "A_full_p90_s": 0, "A_fast_med_s": 0, "A_fast_p90_s": 0,
        "A_fast_basis": "0 by construction: the owner's job and deploy are today's",
        "B_max_min": b3 / 60, "kickoff_margin_s": margin(0), "C_dec": dec, "C_worst": worst, "C_worst_month": wm,
        "C_extra": exm, "estimated": True, "every_board_every_build": True,
        "second_job_s": {"full": job_full, "fast": job_fast, "setup_full": full_setup, "data_full": full_data,
                         "setup_fast": fast_setup, "data_fast": fast_data}}
    # faster_others: the primary with the 11 boards inside 60 s at p90.
    need = TOLERANCE_S / max(full_a["p90"], fast_p90)
    ex = c_extra(min(full_a["med"], TOLERANCE_S), min(fast_med, TOLERANCE_S))
    dec, worst, wm, exm = month_tot(ex)
    v["faster_others"] = {
        "A_full_med_s": None, "A_full_p90_s": TOLERANCE_S, "A_fast_med_s": None, "A_fast_p90_s": TOLERANCE_S,
        "A_fast_basis": "target, not measured: no per-part timing in the CI logs",
        "speedup_needed": 1 / need, "per_team_target_s": TOLERANCE_S / TEAMS,
        "per_team_today_p90_s": max(full_a["p90"], fast_p90) / TEAMS, "B_max_min": 0.0,
        "kickoff_margin_s": margin(TOLERANCE_S), "C_dec": dec, "C_worst": worst, "C_worst_month": wm, "C_extra": exm,
        "estimated": True, "every_board_every_build": True, "measured": False}
    # full_only_fast_rescore: others on every full build (in the job), a re-score only on fast builds.
    ex = c_extra(full_a["med"], 0)
    dec, worst, wm, exm = month_tot(ex)
    v["full_only_fast_rescore"] = {
        "A_full_med_s": full_a["med"], "A_full_p90_s": full_a["p90"], "A_fast_med_s": None, "A_fast_p90_s": None,
        "A_fast_basis": "the re-score does not exist yet: not measured", "B_max_min": 0.0,
        "kickoff_margin_s": None, "C_dec": dec, "C_worst": worst, "C_worst_month": wm, "C_extra": exm,
        "estimated": True, "every_board_every_build": False}
    for x, m in zip(v.values(), meas):
        x["C_dec_measured"] = m          # December at the measured rate (every event, each job rounded up) + the extra
        x["kickoff_margin_today_s"] = margin(0)
    return v


def verdicts(v, billed):
    """The registered PASS rule, unchanged: (1) A p90 <= 60 s fast and full; (2) the kickoff - 22 min cron still
    deploys before kickoff at p90; (3) every board on every build type; (4) worst-month C <= 2,000 if billed."""
    for name, x in v.items():
        c1 = (x["A_full_p90_s"] is not None and x["A_fast_p90_s"] is not None
              and x["A_full_p90_s"] <= TOLERANCE_S and x["A_fast_p90_s"] <= TOLERANCE_S)
        c2 = x["kickoff_margin_s"] is not None and x["kickoff_margin_s"] > 0
        c3 = bool(x["every_board_every_build"])
        c4 = (x["C_worst"] <= BUDGET) if billed else True
        x.update(cond1_A=c1, cond2_kickoff=c2, cond3_every_build=c3, cond4_minutes=c4, billed=billed,
                 b_ok=x["B_max_min"] is not None and x["B_max_min"] <= B_MAX_MIN)
        x["pass"] = bool(c1 and c2 and c3 and c4)
        if name != "all_every_build_one_job":
            x["pass"] = bool(x["pass"] and x["b_ok"])
        if x.get("measured") is False:
            x["pass_note"] = "passes only if the speed-up is found: not shown"
    return v


def f(x, nd=0):
    return "-" if x is None else f"{x:,.{nd}f}"


def md(res):
    L = []
    c, o, d, loc = res["classes"], res["others"], res["cron_delay"], res["local_fast"]
    L.append(f"Runs: {res['n_runs']} of board.yml, ids {res['ids'][0]} to {res['ids'][1]}, "
             f"{res['t0'][:16]} to {res['t1'][:16]} UTC.")
    L.append("")
    L.append("| Build class | runs | built | deployed | gate s | build job s | tests s | board step s | smoke s | "
             "deploy job s | start to deployed s | minutes a run |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    cell = lambda s: "-" if not s["n"] else f"{f(s['med'])} / {f(s['p90'])}"  # noqa: E731
    for name in sorted(c, key=lambda k: -c[k]["runs"]):
        x = c[name]
        L.append(f"| {name} | {x['runs']} | {x['build_ok']} | {x['deployed']} | {cell(x['gate_s'])} | "
                 f"{cell(x['build_s'])} | {cell(x['tests_s'])} | {cell(x['board_s'])} | {cell(x['smoke_s'])} | "
                 f"{cell(x['deploy_s'])} | {cell(x['to_deploy_s'])} | {cell(x['minutes'])} |")
    L.append("")
    L.append("Inside the board step (build log), median / p90 seconds:")
    L.append("")
    L.append("| Build class | n | data | owner's board | 11 others |")
    L.append("|---|---|---|---|---|")
    for name in sorted(c, key=lambda k: -c[k]["runs"]):
        x = c[name]
        if x["owner_s"]["n"]:
            L.append(f"| {name} | {x['owner_s']['n']} | {cell(x['data_s'])} | {cell(x['owner_s'])} | {cell(x['others_s'])} |")
    L.append("")
    t, p = o["total_s"], o["per_team_s"]
    L.append(f"Other boards on CI (budget 600 s): {o['runs_with_budget']} builds, {o['all_11']} built 11 of 11, "
             f"{o['short']} short, {o['trouble_lines']} 'not built' lines, {o['over_budget_600']} over 600 s. "
             f"All 11: median {f(t['med'])} s, p90 {f(t['p90'])} s, max {f(t['max'])} s; per team median "
             f"{f(p['med'], 1)} s, p90 {f(p['p90'], 1)} s, max {f(p['max'], 1)} s. By ISO week (n, median, p90): "
             + "; ".join(f"wk {w}: {s['n']}, {f(s['med'])}, {f(s['p90'])}" for w, s in o["by_iso_week"].items()) + ".")
    if loc:
        L.append(f"Local fast build (FAST_BUILD=1, n = 1, 4 shared CPUs): data {loc.get('data_s')} s, owner's board "
                 f"{loc.get('owner_s')} s, others {loc.get('total_s')} s for {loc.get('built')} of {loc.get('of')}; "
                 f"per team median {f(loc['per_team']['med'], 1)} s, max {f(loc['per_team']['max'], 1)} s"
                 + (f"; not built: {loc['not_built']}" if loc.get("not_built") else "") + ".")
    else:
        L.append("Local fast build: none saved.")
    tn = c.get("fast team-news")
    if tn:
        k, sb = tn["kickoff_margin_s"], tn["start_before_kickoff_s"]
        L.append(f"Team-news builds (schedule {tn['runs'] - tn['dispatched']}, fallback dispatch {tn['dispatched']}): "
                 f"deployed before the kickoff the gate named in {tn['before_kickoff']} of {k['n']}; minutes from deploy "
                 f"to kickoff (negative: after kickoff) median {f((k['med'] or 0) / 60)}, worst tenth "
                 f"{f((tn['kickoff_margin_p10_s'] or 0) / 60)}; the run started a median {f((sb['med'] or 0) / 60)} min "
                 f"before kickoff. A cron at kickoff - {LAST_CRON_MIN} min with today's p90 start-to-deployed "
                 f"({f(tn['to_deploy_s']['p90'])} s) ends {f(-(res['variants']['two_deploys']['kickoff_margin_today_s'] or 0) / 60)} "
                 f"min after kickoff.")
    L.append("")
    r, g = d["regular"], d["gated"]
    L.append(f"Cron delay (scheduled firing to run start; latest firing at or before the start, so a lower bound): "
             f"regular n {r['n']}, median {f((r['med'] or 0) / 60)} min, p90 {f((r['p90'] or 0) / 60)} min, max "
             f"{f((r['max'] or 0) / 60)} min; gated n {g['n']}, median {f((g['med'] or 0) / 60)} min, p90 "
             f"{f((g['p90'] or 0) / 60)} min, max {f((g['max'] or 0) / 60)} min. Scheduled in the period: "
             f"{d['scheduled']['regular']} regular, {d['scheduled']['gated']} gated, {d['scheduled']['ranks']} new-ranks; "
             f"ran: {d['ran']['regular']} regular, {d['ran']['gated_and_ranks']} gated or new-ranks, "
             f"{d['ran']['no_jobs']} with no jobs. Regular builds over 1 h late: {d['regular_over_1h']}, over 4 h: "
             f"{d['regular_over_4h']}. Worst regular: run {d['worst_regular']['id']}, fired "
             f"{d['worst_regular']['fired'][:16]} UTC, started {d['worst_regular']['start'][:16]} UTC, "
             f"{f(d['worst_regular']['delay_s'] / 60)} min.")
    L.append("")
    L.append(f"Billing: timing endpoint, {res['timing']['n']} runs, billable ms total {res['timing']['billable_ms']} "
             f"(run ids {res['timing']['ids']}). Measured minutes if they were billed (each job rounded up), "
             f"{res['t0'][:10]} to {res['t1'][:10]}: {res['measured_minutes']['total']} in all; by event "
             f"{res['measured_minutes']['by_event']}; over 31 days at this rate {res['measured_minutes']['per_31d']}.")
    L.append("")
    L.append("| Month | today (simulated, every cron runs) | regular owner-only builds | regular with others | "
             "fast builds (est.) | new-ranks builds (est.) |")
    L.append("|---|---|---|---|---|---|")
    for m, k in res["months"].items():
        L.append(f"| {m} | {k['today_min']:,} | {k['regular_owner_only']} | {k['regular_with_others']} | "
                 f"{f(k['fast_builds'], 1)} | {f(k['ranks_builds'], 1)} |")
    L.append("")
    L.append("| Variant | A full med / p90 s | A fast med / p90 s | B max min | kickoff margin s | C Dec | C worst | C Dec, measured rate | "
             "(1) | (2) | (3) | (4) | PASS |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    yn = lambda b: "yes" if b else "no"  # noqa: E731
    for name, x in res["variants"].items():
        L.append(f"| {name}{' (est.)' if x['estimated'] else ''} | {f(x['A_full_med_s'])} / {f(x['A_full_p90_s'])} | "
                 f"{f(x['A_fast_med_s'])} / {f(x['A_fast_p90_s'])} | {f(x['B_max_min'], 1)} | "
                 f"{f(x['kickoff_margin_s'])} | {x['C_dec']:,} | {x['C_worst']:,} ({x['C_worst_month']}) | {x['C_dec_measured']:,} | "
                 f"{yn(x['cond1_A'])} | {yn(x['cond2_kickoff'])} | {yn(x['cond3_every_build'])} | "
                 f"{yn(x['cond4_minutes'])} | {yn(x['pass'])}{'*' if x.get('pass_note') else ''} |")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    rows = [r for r in load(a.dir) if r["status"] == "completed"]
    t0 = datetime(2026, 12, 1, tzinfo=UTC)
    t1 = max(r["start"] for r in rows)
    cls = by_class(rows)
    oth = others(rows)
    loc = local_fast(a.dir)
    months, seen = month_counts(rows, t0, t1)
    delay = cron_delay(rows, t0, t1)
    timing = {"n": 0, "billable_ms": 0, "ids": []}
    for p in sorted(glob.glob(str(a.dir / "timing" / "*.json"))):
        t = json.loads(Path(p).read_text())
        timing["n"] += 1
        timing["ids"].append(int(Path(p).stem))
        timing["billable_ms"] += sum(v.get("total_ms", 0) for v in (t.get("billable") or {}).values())
    billed = timing["billable_ms"] > 0
    ev = defaultdict(int)
    for r in rows:
        ev[r["event"]] += r["minutes"]
    days = (t1 - t0).total_seconds() / 86400
    res = {"n_runs": len(rows), "ids": [min(r["id"] for r in rows), max(r["id"] for r in rows)],
           "t0": t0.isoformat(), "t1": t1.isoformat(), "classes": cls, "others": oth, "local_fast": loc,
           "cron_delay": delay, "timing": timing, "billed": billed, "months": months, "seen": seen,
           "measured_minutes": {"total": sum(ev.values()), "by_event": dict(ev),
                                "per_31d": round(sum(ev.values()) / days * 31)},
           "variants": verdicts(variants(cls, oth, loc, months, delay, round(sum(ev.values()) / days * 31)), billed)}
    print(md(res))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
