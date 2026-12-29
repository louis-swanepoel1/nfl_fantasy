"""On-time builds (offline, standard library): board.yml's slot dispatch and the late-cron dedupe.

Owner, option card 29 Dec 2026: "Start builds on time ourselves (Recommended)": an outside timer dispatches
board.yml at each regular cron time with input slot=<the cron's text>; GitHub's own late cron for a slot already
built builds nothing (scripts/slot_gate.py); with no dispatch the late cron still builds. Registry
reports/registry/on_time_builds.jsonl, primary on_time_builds (bars S1-S4 here; nothing refits, so no seeds).

- S1: the slot input accepts exactly board.yml's regular crons (build_due.crons + regular_prefix); anything else
  fails the slot job before any build.
- S2: a slot dispatch gets the same OTHER_TEAMS_BUDGET, FAST_BUILD, gate and live-tests outcome as the slot's
  schedule run (the workflow's own expressions, evaluated); build_due.regular_prefix still reads '10 '.
- S3: decide on synthetic run lists; a synthetic week with the timer on time and GitHub 5 h 13 min late gives one
  counted build per firing (diagnostic on_time_builds_double_count).
- S4: the slot job, the build job's dependence on it and the skip itself are each held by a test here.
- train_blend.yml (TrainSlots, TrainDecide): the same for the weekly training; its slots are all its schedule crons,
  and an earlier same-slot run counts when its train job succeeded or is still running (slot_gate.train_done).
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import build_due as BD  # noqa: E402
import slot_gate as SG  # noqa: E402
from test_train_workflow import load_yaml  # noqa: E402  (the stdlib YAML-subset reader the workflow tests use)

UTC = timezone.utc
BOARD = ROOT / ".github" / "workflows" / "board.yml"
WF = BOARD.read_text()
TODAY_REGULAR = ["10 4 * * *", "10 16 * * 1,2,4,5,6", "10 16 * * 3", "10 1 * * 0,4,6", "10 22 * * 4,5,6"]
LATE = timedelta(hours=5, minutes=13)     # GitHub's median lag on the regular ':10' builds (scripts/dev/build_lag.py)
SLOT_EXPR = "${{ github.event.schedule || inputs.slot }}"


def wf() -> dict:
    return load_yaml(WF)


def T(day, h, m=0, s=0, month=12, year=2026):
    return datetime(year, month, day, h, m, s, tzinfo=UTC)


# ------------------------------------------------------------------------------- GitHub expressions, evaluated
_NAME = re.compile(r"\b(?:github|inputs|needs)(?:\.[A-Za-z_][\w\-]*)+")


def ev(expr: str, ctx: dict):
    """A workflow expression (the subset board.yml uses: ==, !=, !, &&, ||, startsWith, cancelled, string
    literals) evaluated with ctx's values (missing names read null, as GitHub's do)."""
    e = expr.strip()
    if e.startswith("${{"):
        e = e[3:-2]
    parts = re.split(r"('[^']*')", e)
    for i in range(0, len(parts), 2):          # outside string literals only
        p = parts[i].replace("!cancelled()", "True").replace("!=", "\0").replace("!", " not ")
        p = p.replace("\0", "!=").replace("&&", " and ").replace("||", " or ")
        parts[i] = _NAME.sub(lambda m: f"_v({m.group(0)!r})", p)
    env = {"_v": lambda n: ctx.get(n), "startsWith": lambda a, b: str(a or "").startswith(b), "True": True}
    return eval("".join(parts), env)  # noqa: S307  (our own workflow file, offline)


def schedule_ctx(cron, **more):
    return {"github.event_name": "schedule", "github.event.schedule": cron, "github.ref": "refs/heads/main", **more}


def slot_ctx(cron, **more):
    return {"github.event_name": "workflow_dispatch", "github.ref": "refs/heads/main", "inputs.slot": cron,
            "inputs.fast": False, "inputs.fallback": False, "inputs.others": False, **more}


# ------------------------------------------------------------------------------------------- synthetic runs
def run(rid, event, created, slot=None, build="success", deploy="success", status="completed"):
    """An Actions run dict with its jobs (board.yml's job names; the slot step carries the slot)."""
    jobs = []
    if slot is not None:
        jobs.append({"name": "slot", "status": "completed", "conclusion": "success",
                     "steps": [{"name": "Set up job"}, {"name": SG.SLOT_STEP_NAME.format(slot)}]})
    if build is not None:
        b = {"name": "build", "status": status, "conclusion": build if status == "completed" else None,
             "started_at": (created + timedelta(seconds=40)).isoformat()}
        jobs.append(b)
        if status == "completed" and build == "success" and deploy:
            jobs.append({"name": "deploy", "status": "completed", "conclusion": deploy})
    return {"id": rid, "event": event, "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ"), "jobs": jobs}


SLOT = "10 16 * * 1,2,4,5,6"
F = T(29, 16, 10)          # Tuesday 29 Dec 2026 16:10 UTC (18:10 SAST)
NOW = F + LATE             # GitHub's late cron for it


class Slots(unittest.TestCase):
    """S1: the slot input accepts exactly the regular crons of board.yml."""

    def test_regular_slots_are_board_ymls_regular_crons(self):
        prefix = BD.regular_prefix(WF)
        self.assertEqual(prefix, "10 ")
        want = [c for c in BD.crons(WF) if c.startswith(prefix)]
        self.assertEqual(SG.regular_slots(WF), want)
        self.assertEqual(want, TODAY_REGULAR)
        for c in want:
            SG.check(c, WF)

    def test_anything_else_is_rejected(self):
        gated = [c for c in BD.crons(WF) if not c.startswith("10 ")]
        self.assertTrue(gated)
        for bad in ["10 5 * * *", "", "10 4 * * * ", "10  4 * * *", "10 16 * * 1-6", *gated]:
            with self.assertRaises(ValueError, msg=bad):
                SG.check(bad, WF)

    def _main(self, env, api=None, now=NOW):
        api = api or mock.Mock(side_effect=AssertionError("no API read expected"))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            env = {"GITHUB_OUTPUT": str(out), "GITHUB_RUN_ID": "999", **env}
            buf = io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False), contextlib.redirect_stdout(buf):
                rc = SG.main(now=now, workflow_text=WF, api=api)
            return rc, (out.read_text() if out.exists() else ""), buf.getvalue()

    def test_an_unknown_slot_dispatch_fails_before_any_build(self):
        for bad in ["10 5 * * *", "38,53 16 * * 0", "10 4 * * 1"]:
            rc, out, said = self._main({"SLOT_EVENT": "workflow_dispatch", "SLOT": bad, "SLOT_EXTRA": "false"})
            self.assertEqual(rc, 1, bad)
            self.assertEqual(out, "", bad)          # no build= output: the build job's if reads it as not 'true'
            self.assertIn("::error::", said)

    def test_a_slot_dispatch_takes_no_other_input(self):
        rc, out, said = self._main({"SLOT_EVENT": "workflow_dispatch", "SLOT": SLOT, "SLOT_EXTRA": "true"})
        self.assertEqual((rc, out), (1, ""))
        self.assertIn("::error::", said)

    def test_every_regular_slot_dispatch_runs_the_dedupe(self):
        for c in TODAY_REGULAR:
            api = mock.Mock(return_value={"workflow_runs": [], "jobs": []})
            rc, out, _ = self._main({"SLOT_EVENT": "workflow_dispatch", "SLOT": c, "SLOT_EXTRA": "false"}, api)
            self.assertEqual((rc, out.strip()), (0, "build=true"), c)
            api.assert_called_once_with(SG.RUNS_PATH)

    def test_a_gated_cron_passes_without_a_read(self):
        rc, out, _ = self._main({"SLOT_EVENT": "schedule", "SLOT": "38,53 16 * * 0", "SLOT_EXTRA": ""})
        self.assertEqual((rc, out.strip()), (0, "build=true"))

    def test_main_skips_after_a_same_slot_dispatch(self):
        runs = [run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT)]
        api = lambda p: {"workflow_runs": runs} if p == SG.RUNS_PATH else {"jobs": runs[0]["jobs"]}  # noqa: E731
        rc, out, said = self._main({"SLOT_EVENT": "schedule", "SLOT": SLOT, "SLOT_EXTRA": ""}, api)
        self.assertEqual((rc, out.strip()), (0, "build=false"), said)

    def test_main_fails_open_when_the_api_is_unreadable(self):
        api = mock.Mock(side_effect=OSError("HTTP 502"))
        for event in ("schedule", "workflow_dispatch"):
            rc, out, said = self._main({"SLOT_EVENT": event, "SLOT": SLOT, "SLOT_EXTRA": ""}, api)
            self.assertEqual((rc, out.strip()), (0, "build=true"), event)
            self.assertIn("::warning::", said)


class Workflow(unittest.TestCase):
    """S1/S2/S4: the workflow wiring."""

    def setUp(self):
        self.wf = wf()
        self.jobs = self.wf["jobs"]

    def test_dispatch_has_a_slot_input_defaulting_blank(self):
        inputs = self.wf["on"]["workflow_dispatch"]["inputs"]
        self.assertEqual(inputs["slot"]["type"], "string")
        self.assertEqual(inputs["slot"]["default"], "")
        self.assertIn("cron", inputs["slot"]["description"])
        for k in ("fast", "fallback", "others"):           # the existing inputs, unchanged
            self.assertEqual((inputs[k]["type"], inputs[k]["default"]), ("boolean", "false"), k)

    def test_the_slot_job_runs_on_every_schedule_and_slot_dispatch(self):
        job = self.jobs["slot"]
        self.assertNotIn("name", job)        # job names stay ids: ci_gate reads BUILD_JOB / DEPLOY_JOB by name
        self.assertEqual(job["permissions"], {"actions": "read", "contents": "read"})
        cond = job["if"]
        for c in BD.crons(WF):
            self.assertTrue(ev(cond, schedule_ctx(c)), c)
        for c in TODAY_REGULAR + ["10 5 * * *"]:
            self.assertTrue(ev(cond, slot_ctx(c)), c)       # an unknown slot reaches the job, which fails it
        self.assertFalse(ev(cond, slot_ctx("")))
        self.assertFalse(ev(cond, {"github.event_name": "push"}))
        self.assertFalse(ev(cond, {"github.event_name": "pull_request"}))
        # no second startsWith(github.event.schedule, ...): build_due.regular_prefix stays the gate's one place
        self.assertNotIn("startsWith", cond)

    def test_the_slot_step_carries_the_slot(self):
        steps = self.jobs["slot"]["steps"]
        checkout = steps[0]
        self.assertEqual(checkout["uses"], "actions/checkout@v4")
        self.assertEqual(set(checkout["with"]["sparse-checkout"].split()), {"scripts", ".github/workflows"})
        step = next(s for s in steps if s.get("id") == "slot")
        self.assertEqual(step["name"], SG.SLOT_STEP_NAME.format(SLOT_EXPR))
        self.assertEqual(step["env"]["SLOT"], SLOT_EXPR)
        self.assertEqual(step["env"]["SLOT_EVENT"], "${{ github.event_name }}")
        self.assertEqual(step["env"]["GITHUB_TOKEN"], "${{ github.token }}")
        self.assertEqual(step["run"], "python3 scripts/slot_gate.py")
        self.assertEqual(self.jobs["slot"]["outputs"]["build"], "${{ steps.slot.outputs.build }}")

    def test_the_build_waits_for_the_slot_decision(self):
        b = self.jobs["build"]
        self.assertEqual(b["needs"], ["gate", "slot"])
        cond = b["if"]
        gate_skipped = {"needs.gate.result": "skipped"}
        cases = [
            (schedule_ctx(SLOT, **gate_skipped, **{"needs.slot.result": "success", "needs.slot.outputs.build": "true"}), True),
            (schedule_ctx(SLOT, **gate_skipped, **{"needs.slot.result": "success", "needs.slot.outputs.build": "false"}), False),
            (schedule_ctx(SLOT, **gate_skipped, **{"needs.slot.result": "failure"}), True),       # fail-open
            (slot_ctx(SLOT, **gate_skipped, **{"needs.slot.result": "success", "needs.slot.outputs.build": "true"}), True),
            (slot_ctx(SLOT, **gate_skipped, **{"needs.slot.result": "success", "needs.slot.outputs.build": "false"}), False),
            (slot_ctx("10 5 * * *", **gate_skipped, **{"needs.slot.result": "failure"}), False),   # unknown slot
            ({"github.event_name": "push", **gate_skipped, "needs.slot.result": "skipped"}, True),
            ({"github.event_name": "pull_request", **gate_skipped, "needs.slot.result": "skipped"}, True),
            (schedule_ctx("38,53 16 * * 0", **{"needs.gate.result": "success", "needs.gate.outputs.build": "false",
                                                "needs.slot.result": "success", "needs.slot.outputs.build": "true"}), False),
            (schedule_ctx("38,53 16 * * 0", **{"needs.gate.result": "success", "needs.gate.outputs.build": "true",
                                                "needs.slot.result": "success", "needs.slot.outputs.build": "true"}), True),
        ]
        for ctx, want in cases:
            self.assertEqual(bool(ev(cond, ctx)), want, ctx)

    def _budget_expr(self):
        step = next(s for s in self.jobs["build"]["steps"] if s.get("name") == "Build data/board.json")
        return step["env"]["OTHER_TEAMS_BUDGET"]

    def test_the_budget_names_the_same_crons_for_schedule_and_slot(self):
        line = next(ln for ln in WF.splitlines() if "OTHER_TEAMS_BUDGET:" in ln)
        self.assertEqual(tuple(re.findall(r"github\.event\.schedule == '([^']+)'", line)), BD.OTHERS_CRONS)
        self.assertEqual(tuple(re.findall(r"inputs\.slot == '([^']+)'", line)), BD.OTHERS_CRONS)

    def test_a_slot_run_builds_like_its_schedule_run(self):
        budget = self._budget_expr()
        fast = self.jobs["build"]["env"]["FAST_BUILD"]
        gate = self.jobs["gate"]["if"]
        live = self.jobs["live-tests"]["if"]
        after = {"needs.gate.result": "skipped", "needs.build.result": "success"}
        for c in TODAY_REGULAR:
            s, d = schedule_ctx(c, **after), slot_ctx(c, **after)
            self.assertEqual(ev(budget, s), ev(budget, d), c)
            self.assertEqual(ev(budget, d), "600" if c in BD.OTHERS_CRONS else "0", c)
            self.assertEqual((ev(fast, s), ev(fast, d)), ("0", "0"), c)
            self.assertEqual((bool(ev(gate, s)), bool(ev(gate, d))), (False, False), c)
            self.assertEqual((bool(ev(live, s)), bool(ev(live, d))), (False, False), c)
        # the ordinary manual run and the push are unchanged
        self.assertTrue(ev(live, slot_ctx("", **after)))
        self.assertEqual(ev(budget, slot_ctx("", **after)), "0")
        self.assertEqual(ev(budget, slot_ctx("", **after, **{"inputs.others": True})), "600")
        self.assertEqual(ev(budget, {"github.event_name": "push", "github.ref": "refs/heads/main"}), "600")

    def test_the_regular_prefix_is_still_one_place(self):
        self.assertEqual(BD.regular_prefix(WF), "10 ")
        self.assertEqual(len(re.findall(r"startsWith\(\s*github\.event\.schedule", WF)), 1)

    def test_on_the_offline_test_list(self):
        self.assertIn("tests.test_on_time_builds", self.wf["env"]["OFFLINE_TESTS"].split())


class Decide(unittest.TestCase):
    """S3: the late cron of a slot already built builds nothing; everything else builds."""

    def d(self, runs, now=NOW, slot=SLOT, event="schedule", me=999, **kw):
        return SG.decide(slot, event, now, runs, me, **kw)

    def test_firing_is_the_latest_at_or_before_now(self):
        self.assertEqual(SG.firing(SLOT, NOW), F)
        self.assertEqual(SG.firing(SLOT, F - timedelta(seconds=30)), F)      # an early timer: today's firing
        self.assertEqual(SG.firing(SLOT, F - timedelta(minutes=3)), T(28, 16, 10))
        self.assertEqual(SG.firing("10 22 * * 4,5,6", T(2, 3, 23, month=1, year=2027)), T(1, 22, 10, month=1, year=2027))

    def test_skip_after_a_same_slot_dispatch(self):
        build, why = self.d([run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT)])
        self.assertFalse(build, why)
        self.assertIn("skip", why)

    def test_skip_while_it_runs(self):
        self.assertFalse(self.d([run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT, status="in_progress")])[0])

    def test_an_early_timer_within_tolerance_counts(self):
        self.assertFalse(self.d([run(5, "workflow_dispatch", F - timedelta(seconds=90), SLOT)])[0])
        self.assertTrue(self.d([run(5, "workflow_dispatch", F - timedelta(minutes=3), SLOT)])[0])

    def test_build_when_nothing_covers_it(self):
        cases = {
            "none": [],
            "failed": [run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT, build="failure")],
            "cancelled": [run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT, build="cancelled")],
            "deploy failed": [run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT, deploy="failure")],
            "slot stopped it": [run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT, build="skipped")],
            "another slot": [run(5, "workflow_dispatch", T(29, 4, 10, 3), "10 4 * * *")],
            "yesterday's": [run(5, "workflow_dispatch", T(28, 16, 10, 3), SLOT)],
            "a push": [run(5, "push", F + timedelta(minutes=30))],
            "a pull request": [{**run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT), "event": "pull_request"}],
            "this run": [run(999, "schedule", F + timedelta(seconds=4), SLOT)],
            "a team-news run": [run(5, "schedule", F + timedelta(hours=1), "38,53 16 * * 0")],
        }
        for name, runs in cases.items():
            build, why = self.d(runs)
            self.assertTrue(build, f"{name}: {why}")

    def test_fail_open_when_a_read_raises(self):
        def boom(_):
            raise OSError("HTTP 502")
        build, why = self.d([run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT)], jobs=boom)
        self.assertTrue(build)
        self.assertIn("fail-open", why)
        self.assertTrue(self.d([{"id": 5, "created_at": "not a time"}])[0])

    def test_a_second_dispatch_of_the_same_slot_skips(self):
        first = run(5, "workflow_dispatch", F + timedelta(seconds=4), SLOT)
        self.assertFalse(self.d([first], now=F + timedelta(minutes=1), event="workflow_dispatch", me=6)[0])
        # ... and a dispatch after GitHub's own cron already built it
        cron = run(7, "schedule", F + timedelta(minutes=2), SLOT)
        self.assertFalse(self.d([cron], now=F + timedelta(minutes=3), event="workflow_dispatch", me=8)[0])

    def test_an_early_timer_does_not_read_yesterdays_build(self):
        yday = run(5, "workflow_dispatch", T(28, 16, 10, 4), SLOT)
        self.assertTrue(self.d([yday], now=F - timedelta(seconds=30), event="workflow_dispatch", me=6)[0])


def replay(start, end, timer=True, late=LATE, retry=False):
    """A synthetic stretch: the timer dispatches each regular firing on time (5 s after; a retry 40 s later),
    GitHub's cron fires `late`. Each run decides on the runs created before it; a build that runs succeeds.
    Returns {firing: full builds counted for it}."""
    events = []
    for c in TODAY_REGULAR:
        for f in BD.firings(c, start, end):
            if timer:
                events.append((f + timedelta(seconds=5), "workflow_dispatch", c, f))
                if retry:
                    events.append((f + timedelta(seconds=45), "workflow_dispatch", c, f))
            events.append((f + late, "schedule", c, f))
    runs, built, rid = [], {}, 0
    for t, event, c, f in sorted(events):
        rid += 1
        build, _ = SG.decide(c, event, t, list(reversed(runs)), rid)
        runs.append(run(rid, event, t, c, build="success" if build else "skipped"))
        built[f] = built.get(f, 0) + bool(build)
    return built


class Replay(unittest.TestCase):
    """Diagnostic on_time_builds_double_count: full builds per slot firing (expected 1)."""

    def test_one_build_per_firing(self):
        week0, week1 = T(27, 0), T(3, 0, month=1, year=2027)     # Sun 27 Dec 2026 - Sat 2 Jan 2027, UTC
        for kw in ({}, {"retry": True}, {"timer": False}, {"late": timedelta(minutes=1)}):
            built = replay(week0, week1, **kw)
            self.assertEqual(len(built), 19, kw)          # 19 regular builds a week
            self.assertEqual(set(built.values()), {1}, kw)
        week = replay(week0, week1)
        firings = len(week)
        per = sum(week.values()) / firings
        print(f"\non_time_builds_double_count: {sum(week.values())} full builds / {firings} firings = {per:.2f} "
              f"(timer on time, GitHub {LATE} late)")
        self.assertEqual(per, 1.0)
        self.assertEqual({BD.firings(c, week0, week1) != [] for c in TODAY_REGULAR}, {True})



# ------------------------------------------------------------------------------------------ train_blend.yml
TRAIN = ROOT / ".github" / "workflows" / "train_blend.yml"
TRAIN_WF = TRAIN.read_text()
TRAIN_SLOTS = ["17 13 * 9-12 2", "17 13 * 9-12 3"]     # Tuesday's training and Wednesday's catch-up
TUE = T(15, 13, 17)                                    # Tuesday 15 Dec 2026 13:17 UTC (15:17 SAST)


def train_run(rid, event, created, slot=None, train="success", status="completed"):
    """A train_blend.yml run dict with its jobs (slot job's step carries the slot; the train job's id is 'train')."""
    jobs = []
    if slot is not None:
        jobs.append({"name": "slot", "status": "completed", "conclusion": "success",
                     "steps": [{"name": "Set up job"}, {"name": SG.SLOT_STEP_NAME.format(slot)}]})
    if train is not None:
        jobs.append({"name": SG.TRAIN_JOB, "status": status, "conclusion": train if status == "completed" else None})
    return {"id": rid, "event": event, "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ"), "jobs": jobs}


class TrainSlots(unittest.TestCase):
    """S1 for train_blend.yml: its slot input accepts exactly its own schedule crons; S4: the dedupe is wired."""

    def setUp(self):
        self.wf = load_yaml(TRAIN_WF)
        self.jobs = self.wf["jobs"]

    def test_slots_are_exactly_the_files_crons(self):
        crons = [c["cron"] for c in self.wf["on"]["schedule"]]
        self.assertEqual(SG.train_slots(TRAIN_WF), crons)
        self.assertEqual(crons, TRAIN_SLOTS)
        self.assertEqual(SG.WORKFLOWS["train_blend.yml"][0], TRAIN)
        for c in crons:
            SG.check(c, TRAIN_WF, "train_blend.yml")
        for bad in ["17 13 * 9-12 4", "", "17 13 * * 2", "17 13 * 9-12 2 ", *TODAY_REGULAR]:
            with self.assertRaises(ValueError, msg=bad):
                SG.check(bad, TRAIN_WF, "train_blend.yml")
        for c in crons:                                    # and board.yml never takes a training slot
            with self.assertRaises(ValueError):
                SG.check(c, WF)

    def test_dispatch_has_a_slot_input_and_the_old_ones_unchanged(self):
        inputs = self.wf["on"]["workflow_dispatch"]["inputs"]
        self.assertEqual((inputs["slot"]["type"], inputs["slot"]["default"]), ("string", ""))
        self.assertEqual(set(inputs), {"season", "week", "force", "slot"})
        self.assertEqual((inputs["force"]["type"], inputs["force"]["default"]), ("boolean", "false"))

    def test_the_slot_job(self):
        job = self.jobs["slot"]
        self.assertNotIn("name", job)
        self.assertEqual(job["permissions"], {"actions": "read", "contents": "read"})
        self.assertEqual(self.wf["permissions"], {"contents": "read"})      # blend-train is pushed to the private repo
        cond = job["if"]
        for c in TRAIN_SLOTS:
            self.assertTrue(ev(cond, schedule_ctx(c)), c)
            self.assertTrue(ev(cond, slot_ctx(c)), c)
        self.assertTrue(ev(cond, slot_ctx("17 13 * 9-12 4")))       # reaches the job, which fails it
        self.assertFalse(ev(cond, slot_ctx("")))                     # an ordinary manual run: no slot job
        step = next(s for s in job["steps"] if s.get("id") == "slot")
        self.assertEqual(step["name"], SG.SLOT_STEP_NAME.format(SLOT_EXPR))
        self.assertEqual(step["env"]["SLOT"], SLOT_EXPR)
        self.assertEqual(step["env"]["SLOT_EVENT"], "${{ github.event_name }}")
        self.assertEqual(step["env"]["GITHUB_TOKEN"], "${{ github.token }}")
        self.assertEqual(step["run"], "python3 scripts/slot_gate.py --workflow train_blend.yml")
        self.assertEqual(job["outputs"]["build"], "${{ steps.slot.outputs.build }}")
        extra = step["env"]["SLOT_EXTRA"]
        blank = {"inputs.season": "", "inputs.week": "", "inputs.force": False}
        self.assertFalse(ev(extra, slot_ctx(TRAIN_SLOTS[0], **blank)))
        for k, v in (("inputs.season", "2026"), ("inputs.week", "14"), ("inputs.force", True)):
            self.assertTrue(ev(extra, slot_ctx(TRAIN_SLOTS[0], **{**blank, k: v})), k)

    def test_the_train_job_waits_for_the_slot_decision(self):
        t = self.jobs["train"]
        self.assertEqual(t["needs"], "slot")
        cond = t["if"]
        self.assertEqual(cond, "${{ !cancelled() && (needs.slot.result == 'skipped' || needs.slot.outputs.build == 'true') }}")
        cases = [
            ({"needs.slot.result": "success", "needs.slot.outputs.build": "true"}, True),
            ({"needs.slot.result": "success", "needs.slot.outputs.build": "false"}, False),
            ({"needs.slot.result": "skipped"}, True),               # a manual run without a slot
            ({"needs.slot.result": "failure"}, False),              # unknown slot: no training
        ]
        for ctx, want in cases:
            self.assertEqual(bool(ev(cond, ctx)), want, ctx)

    def test_a_slot_dispatch_trains_like_the_schedule_run(self):
        # nothing in the train job reads the event: a slot dispatch with blank inputs takes the schedule's path
        train_text = TRAIN_WF[TRAIN_WF.index("\n  train:\n"):]
        self.assertNotIn("github.event_name", train_text)
        self.assertNotIn("github.event.schedule", train_text)
        self.assertNotIn("inputs.slot", train_text)

    def test_the_concurrency_group_is_kept(self):
        self.assertEqual(self.wf["concurrency"], {"group": "train-blend", "cancel-in-progress": "false"})


class TrainDecide(unittest.TestCase):
    """S3 for train_blend.yml: the late Tuesday cron after a same-slot dispatch trains nothing."""

    SLOT = TRAIN_SLOTS[0]

    def d(self, runs, now=TUE + LATE, event="schedule", me=999, **kw):
        return SG.decide(self.SLOT, event, now, runs, me, done=SG.train_done, **kw)

    def test_firing(self):
        self.assertEqual(SG.firing(self.SLOT, TUE + LATE), TUE)
        self.assertIsNone(SG.firing(self.SLOT, T(5, 13, 17, month=1, year=2027)))   # January: no firing

    def test_skips_the_late_cron_after_a_same_slot_dispatch(self):
        for status in ("completed", "in_progress"):
            build, why = self.d([train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), self.SLOT,
                                           status=status)])
            self.assertFalse(build, f"{status}: {why}")

    def test_trains_when_nothing_covers_it(self):
        cases = {
            "none": [],
            "failed": [train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), self.SLOT, train="failure")],
            "cancelled": [train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), self.SLOT, train="cancelled")],
            "slot said no": [train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), self.SLOT, train="skipped")],
            "Wednesday's slot": [train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), TRAIN_SLOTS[1])],
            "last week's": [train_run(5, "workflow_dispatch", TUE - timedelta(days=7) + timedelta(seconds=4), self.SLOT)],
            "a manual run": [train_run(5, "workflow_dispatch", TUE + timedelta(minutes=30))],
        }
        for name, runs in cases.items():
            build, why = self.d(runs)
            self.assertTrue(build, f"{name}: {why}")

    def test_wednesday_catch_up_is_its_own_slot(self):
        tue = train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), self.SLOT)
        wed = SG.decide(TRAIN_SLOTS[1], "workflow_dispatch", TUE + timedelta(days=1, seconds=5), [tue], 6,
                        done=SG.train_done)
        self.assertTrue(wed[0], wed[1])

    def test_fail_open_when_the_reader_raises(self):
        def boom(_):
            raise OSError("HTTP 502")
        build, why = self.d([train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), self.SLOT)], jobs=boom)
        self.assertTrue(build)
        self.assertIn("fail-open", why)

    def test_the_board_rule_is_not_the_train_rule(self):
        # a successful train run has no build/deploy jobs: board_done would never count it
        self.assertFalse(SG.board_done(train_run(5, "x", TUE, self.SLOT)["jobs"]))
        self.assertTrue(SG.train_done(train_run(5, "x", TUE, self.SLOT)["jobs"]))

    def _main(self, env, api, argv=("--workflow", "train_blend.yml"), now=TUE + LATE):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            env = {"GITHUB_OUTPUT": str(out), "GITHUB_RUN_ID": "999", **env}
            buf = io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False), contextlib.redirect_stdout(buf):
                rc = SG.main(now=now, workflow_text=TRAIN_WF, api=api, argv=list(argv))
            return rc, (out.read_text() if out.exists() else ""), buf.getvalue()

    def test_main_reads_the_train_runs_and_skips(self):
        runs = [train_run(5, "workflow_dispatch", TUE + timedelta(seconds=4), self.SLOT)]
        paths = []

        def api(p):
            paths.append(p)
            return {"workflow_runs": runs} if p == SG.TRAIN_RUNS_PATH else {"jobs": runs[0]["jobs"]}
        rc, out, said = self._main({"SLOT_EVENT": "schedule", "SLOT": self.SLOT, "SLOT_EXTRA": ""}, api)
        self.assertEqual((rc, out.strip()), (0, "build=false"), said)
        self.assertEqual(paths[0], SG.TRAIN_RUNS_PATH)
        self.assertEqual(SG.TRAIN_RUNS_PATH, "actions/workflows/train_blend.yml/runs?branch=main&per_page=100")

    def test_main_trains_with_none_and_fails_open(self):
        rc, out, _ = self._main({"SLOT_EVENT": "workflow_dispatch", "SLOT": self.SLOT, "SLOT_EXTRA": "false"},
                                mock.Mock(return_value={"workflow_runs": []}), now=TUE + timedelta(seconds=5))
        self.assertEqual((rc, out.strip()), (0, "build=true"))
        rc, out, said = self._main({"SLOT_EVENT": "schedule", "SLOT": self.SLOT, "SLOT_EXTRA": ""},
                                   mock.Mock(side_effect=OSError("HTTP 502")))
        self.assertEqual((rc, out.strip()), (0, "build=true"))
        self.assertIn("::warning::", said)

    def test_main_refuses_an_unknown_slot_or_extra_inputs(self):
        no_read = mock.Mock(side_effect=AssertionError("no API read expected"))
        for env in ({"SLOT": "17 13 * 9-12 4", "SLOT_EXTRA": "false"}, {"SLOT": "10 4 * * *", "SLOT_EXTRA": "false"},
                    {"SLOT": self.SLOT, "SLOT_EXTRA": "true"}):
            rc, out, said = self._main({"SLOT_EVENT": "workflow_dispatch", **env}, no_read)
            self.assertEqual((rc, out), (1, ""), env)
            self.assertIn("::error::", said)
        rc, _, said = self._main({"SLOT_EVENT": "schedule", "SLOT": self.SLOT}, no_read, argv=["--workflow", "x.yml"])
        self.assertEqual(rc, 1)

    def test_one_training_per_firing_over_the_season_end(self):
        start, end = T(1, 0), T(1, 0, month=1, year=2027)         # December 2026: 5 Tuesdays, 5 Wednesdays
        events = []
        for c in TRAIN_SLOTS:
            for f in BD.firings(c, start, end):
                events += [(f + timedelta(seconds=5), "workflow_dispatch", c, f), (f + LATE, "schedule", c, f)]
        runs, trained, rid = [], {}, 0
        for t, event, c, f in sorted(events):
            rid += 1
            go, _ = SG.decide(c, event, t, list(reversed(runs)), rid, done=SG.train_done)
            runs.append(train_run(rid, event, t, c, train="success" if go else "skipped"))
            trained[f] = trained.get(f, 0) + bool(go)
        self.assertEqual(len(trained), 10)
        self.assertEqual(set(trained.values()), {1})



class TimerDoc(unittest.TestCase):
    """S6/S5: docs/timer_setup.md has one exact body per slot of both workflows, the URLs, and no token."""

    DOC = (ROOT / "docs" / "timer_setup.md").read_text()

    def test_one_body_per_slot(self):
        bodies = re.findall(r'`(\{"ref":"main","inputs":\{"slot":"([^"]+)"\}\})`', self.DOC)
        self.assertEqual([b[1] for b in bodies], SG.regular_slots(WF) + SG.train_slots(TRAIN_WF))
        for body, _ in bodies:
            self.assertEqual(set(json.loads(body)), {"ref", "inputs"})

    def test_urls_headers_and_no_secret(self):
        for wfname in ("board.yml", "train_blend.yml"):
            self.assertIn(f"https://api.github.com/repos/louis-swanepoel1/nfl_fantasy/actions/workflows/{wfname}/dispatches",
                          self.DOC)
        for h in ("application/vnd.github+json", "X-GitHub-Api-Version", "2022-11-28", "Content-Type", "POST", "204",
                  "Time zone: UTC", "Only select repositories", "Read and write"):
            self.assertIn(h, self.DOC)
        for m in re.findall(r"Bearer (\S+)", self.DOC):
            self.assertTrue(m.startswith("<token>"), m)
        self.assertIsNone(re.search(r"gh[pousr]_[A-Za-z0-9]{10,}|github_pat_", self.DOC))


if __name__ == "__main__":
    unittest.main()
