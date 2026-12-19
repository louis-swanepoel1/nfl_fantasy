"""Offline tests for the team-news CI gate's view of other runs (scripts/ci_gate.py) and for
the workflow's structure (.github/workflows/board.yml): which runs count as a build, the
offline-test list written once, the numpy job and the live-data job off the deploy path.

Synthetic data only, no network (the GitHub API is mocked).
    python -m unittest tests.test_ci_gate -v
"""
import io
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from datetime import datetime, timedelta, timezone
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ci_gate  # noqa: E402

UTC = timezone.utc
WORKFLOW = ROOT / ".github" / "workflows" / "board.yml"
NOW = datetime(2026, 12, 6, 17, 0, tzinfo=UTC)       # Sunday, early window open (kickoff 18:00)
K = datetime(2026, 12, 6, 18, 0, tzinfo=UTC)


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _job(name, status, conclusion=None, started=None):
    # The jobs API gives every job a started_at, skipped and queued ones included.
    return {"name": name, "status": status, "conclusion": conclusion, "started_at": _iso(started or T)}


class FakeAPI:
    """actions/workflows/board.yml/runs and actions/runs/{id}/jobs, from a dict of runs."""

    def __init__(self, runs: dict):
        self.runs = runs        # id -> (run dict, jobs list)
        self.calls = []

    def __call__(self, path: str) -> dict:
        self.calls.append(path)
        if path.startswith("actions/workflows/board.yml/runs"):
            return {"workflow_runs": [dict(r, id=i) for i, (r, _) in self.runs.items()]}
        m = re.match(r"actions/runs/(\d+)/jobs", path)
        if m:
            return {"jobs": self.runs[int(m.group(1))][1]}
        raise AssertionError(path)


def _run(event, status, conclusion, started):
    return {"event": event, "status": status, "conclusion": conclusion,
            "run_started_at": _iso(started), "created_at": _iso(started)}


T = NOW - timedelta(minutes=20)       # 16:40: after the inactives for 18:00 (16:30)

# Each case: a run in the window, and whether it counts as a build.
CASES = {
    # queued behind the concurrency group: no jobs yet
    "pending run": ((_run("schedule", "pending", None, T), []), False),
    # running its own gate; the build job waits for it
    "gate still running": ((_run("schedule", "in_progress", None, T),
                            [_job("gate", "in_progress", None, T), _job("build", "queued")]), False),
    # the gate said no: the workflow ends "success" but nothing was built
    "gate-skipped": ((_run("schedule", "completed", "success", T),
                      [_job("gate", "completed", "success", T), _job("build", "completed", "skipped"),
                       _job("deploy", "completed", "skipped")]), False),
    "failed build": ((_run("schedule", "completed", "failure", T),
                      [_job("gate", "completed", "success", T),
                       _job("build", "completed", "failure", T + timedelta(minutes=1)),
                       _job("deploy", "completed", "skipped")]), False),
    "build failing, run still going": ((_run("schedule", "in_progress", None, T),
                                        [_job("gate", "completed", "success", T),
                                         _job("build", "completed", "failure", T + timedelta(minutes=1)),
                                         _job("deploy", "queued")]), False),
    "deploy failed": ((_run("push", "completed", "failure", T),
                       [_job("gate", "completed", "skipped"), _job("build", "completed", "success", T),
                        _job("deploy", "completed", "failure", T + timedelta(minutes=7))]), False),
    "successful build": ((_run("schedule", "completed", "success", T),
                          [_job("gate", "completed", "success", T),
                           _job("build", "completed", "success", T + timedelta(minutes=1)),
                           _job("deploy", "completed", "success", T + timedelta(minutes=7))]), True),
    "build in progress": ((_run("push", "in_progress", None, T),
                           [_job("gate", "completed", "skipped"), _job("build", "in_progress", None, T),
                            _job("numpy-tests", "in_progress", None, T)]), True),
}


class BuildStart(unittest.TestCase):
    def test_each_kind_of_run(self):
        for name, ((run, jobs), counts) in CASES.items():
            with self.subTest(name):
                self.assertEqual(ci_gate.build_start(jobs) is not None, counts, name)

    def test_recent_runs_with_a_mocked_api_counts_only_real_builds(self):
        for name, ((run, jobs), counts) in CASES.items():
            with self.subTest(name):
                api = FakeAPI({101: (run, jobs)})
                with mock.patch.object(ci_gate, "_api", api), mock.patch.dict(os.environ, {"GITHUB_RUN_ID": "999"}):
                    got = ci_gate.recent_runs(NOW)
                self.assertEqual(bool(got), counts, (name, got))
                # ... and the gate builds exactly when no real build covers the window.
                self.assertEqual(ci_gate.decide([K], NOW, got)[0], not counts, name)

    def test_build_start_is_the_build_jobs_start(self):
        (run, jobs), _ = CASES["successful build"]
        self.assertEqual(ci_gate.build_start(jobs), T + timedelta(minutes=1))

    def test_one_failed_build_does_not_close_the_window(self):
        # INF-8: a failed build, then a run stopped by the gate while it was going: the window
        # stays open for the next cron.
        runs = {1: CASES["failed build"][0], 2: CASES["gate-skipped"][0], 3: CASES["pending run"][0]}
        with mock.patch.object(ci_gate, "_api", FakeAPI(runs)), mock.patch.dict(os.environ, {"GITHUB_RUN_ID": "999"}):
            self.assertEqual(ci_gate.recent_runs(NOW), [])
        self.assertTrue(ci_gate.decide([K], NOW, [])[0])

    def test_own_run_pull_requests_and_old_runs_are_not_read(self):
        (run, jobs), _ = CASES["successful build"]
        old = dict(run, run_started_at=_iso(NOW - timedelta(hours=5)), created_at=_iso(NOW - timedelta(hours=5)))
        api = FakeAPI({7: (run, jobs), 8: (dict(run, event="pull_request"), jobs), 9: (old, jobs)})
        with mock.patch.object(ci_gate, "_api", api), mock.patch.dict(os.environ, {"GITHUB_RUN_ID": "7"}):
            self.assertEqual(ci_gate.recent_runs(NOW), [])
        self.assertEqual([c for c in api.calls if "/jobs" in c], [])


# ---------------------------------------------------------------------------
# The workflow's structure (no yaml module: a line-based reading of board.yml)
# ---------------------------------------------------------------------------
def _jobs() -> dict[str, str]:
    """Top-level job name -> its block of text."""
    text = WORKFLOW.read_text()
    body = text[text.index("\njobs:\n") + len("\njobs:\n"):]
    out, name = {}, None
    for line in body.splitlines():
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            name = m.group(1)
            out[name] = ""
        elif name:
            out[name] += line + "\n"
    return out


def _field(block: str, key: str) -> str:
    m = re.search(rf"^    {key}:\s*(.+)$", block, re.M)
    return m.group(1).strip() if m else ""


class Workflow(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text()
        self.jobs = _jobs()

    def test_gate_job_names_match_the_workflow(self):
        self.assertIn(ci_gate.BUILD_JOB, self.jobs)
        self.assertIn(ci_gate.DEPLOY_JOB, self.jobs)
        for name, block in self.jobs.items():
            self.assertNotRegex(block, r"^    name:", f"{name}: a job name would change the jobs API's name")

    def test_offline_tests_never_see_the_fast_build_switch(self):
        """A team-news build sets FAST_BUILD=1 for the whole build job; tests that read it took the
        fast path and failed (4 Dec 2026), so no team-news build could deploy. The gate step runs
        them with it off, and the local gate drops it too."""
        m = re.search(r"- name: Offline tests \(gate\)\n((?:        .+\n)+)", self.text)
        self.assertIsNotNone(m, "the build job's offline test step")
        self.assertRegex(m.group(1), r'env:\n\s+FAST_BUILD: "0"')
        sys.path.insert(0, str(ROOT / "scripts" / "dev"))
        import gate
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"FAST_BUILD": "1", "OTHER_TEAMS_BUDGET": "600"}):
            env = gate.clean_env()
        self.assertNotIn("FAST_BUILD", env)
        self.assertNotIn("OTHER_TEAMS_BUDGET", env)

    def _env_list(self, name: str) -> list[str]:
        m = re.search(rf"^  {name}: >-\n((?:    .+\n)+)", self.text, re.M)
        self.assertIsNotNone(m, f"workflow-level env {name}")
        return m.group(1).split()

    def test_offline_list_is_written_once_and_every_test_module_runs(self):
        mods = self._env_list("OFFLINE_TESTS")
        train = self._env_list("TRAIN_TESTS")
        for lst in (mods, train):
            self.assertEqual(len(lst), len(set(lst)))
            for mod in lst:
                self.assertTrue((ROOT / (mod.replace(".", "/") + ".py")).exists(), mod)
        self.assertEqual(set(mods) & set(train), set(), "a module in both lists")
        self.assertIn("tests.test_ci_gate", mods)
        # The switch's guards stay in the deploy gate (fast): blend_live.apply's early return and the workflows.
        for m in ("tests.test_blend_live", "tests.test_blend_model", "tests.test_train_workflow",
                  "tests.test_features_store", "tests.test_fs_live", "tests.test_fs_champ", "tests.test_fs_facts"):
            self.assertIn(m, mods)
        # The feature store's slow suites run in the numpy job only (pull requests and pushes).
        self.assertEqual(set(train), {f"tests.test_fs_{k}" for k in ("team", "avail", "player", "scheme", "cross",
                                                                     "role")})
        # No job spells out its own list: the gate reads OFFLINE_TESTS, the numpy job reads both.
        self.assertEqual(self.text.count("tests.test_offline"), 1)
        self.assertIn("python -m unittest $OFFLINE_TESTS", self.jobs["build"])
        self.assertNotIn("TRAIN_TESTS", self.jobs["build"])
        self.assertIn('os.environ["OFFLINE_TESTS"].split()', self.jobs["numpy-tests"])
        self.assertIn('os.environ["TRAIN_TESTS"].split()', self.jobs["numpy-tests"])
        # ... and the local gate runs both.
        sys.path.insert(0, str(ROOT / "scripts" / "dev"))
        import gate
        self.assertEqual(gate.gate_list(self.text), mods + train)

    def test_local_gate_reads_both_lists(self):
        sys.path.insert(0, str(ROOT / "scripts" / "dev"))
        import gate
        yml = ("env:\n  OFFLINE_TESTS: >-\n    tests.test_offline tests.test_a\n    tests.test_b\n"
               "  TRAIN_TESTS: >-\n    tests.test_c\njobs:\n  x:\n    run: python -m unittest $OFFLINE_TESTS\n")
        self.assertEqual(gate.gate_list(yml), ["tests.test_offline", "tests.test_a", "tests.test_b", "tests.test_c"])
        self.assertEqual(gate.env_list(yml, "TRAIN_TESTS"), ["tests.test_c"])

    def test_numpy_job_runs_on_pull_requests_and_pushes_only(self):
        nj = self.jobs["numpy-tests"]
        self.assertEqual(_field(nj, "if"), "github.event_name == 'pull_request' || github.event_name == 'push'")
        self.assertIn("pip install --quiet numpy", nj)
        self.assertNotIn("continue-on-error", nj)
        self.assertEqual(_field(nj, "needs"), "")
        # The deploy path never waits for it, and stays standard library only.
        for job in ("gate", "build", "deploy"):
            self.assertNotIn("numpy-tests", _field(self.jobs[job], "needs"), job)
            self.assertNotIn("pip install", self.jobs[job], job)

    def _numpy_check(self) -> str:
        """The numpy job's test runner, as the shell would get it (YAML indent removed)."""
        nj = self.jobs["numpy-tests"]
        m = re.search(r"python - <<'EOF'\n(.*?)\n\s*EOF\n", nj, re.S)
        self.assertIsNotNone(m)
        return textwrap.dedent(m.group(1))

    def test_numpy_job_fails_on_any_numpy_skip_and_passes_other_skips(self):
        reasons = set()
        for f in (ROOT / "tests").glob("test_*.py"):
            for r in re.findall(r"unittest\.skip(?:If|Unless)\([^,]+,\s*\"([^\"]+)\"", f.read_text()):
                if "numpy" in r.lower():
                    reasons.add(r)
        self.assertGreaterEqual(len(reasons), 2, reasons)    # "numpy not installed", "... needs numpy"
        code = self._numpy_check()
        cases = [(r, 1) for r in sorted(reasons)] + [("no data/board.json built", 0)]
        with tempfile.TemporaryDirectory() as d:
            for i, (reason, want) in enumerate(cases):
                mod = f"fake_skip_{i}"
                Path(d, mod + ".py").write_text(
                    "import unittest\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_ok(self):\n        pass\n"
                    f"    @unittest.skip({reason!r})\n"
                    "    def test_skipped(self):\n        pass\n")
                p = subprocess.run([sys.executable, "-"], input=code, text=True, cwd=d, capture_output=True,
                                   env=dict(os.environ, OFFLINE_TESTS=mod, TRAIN_TESTS=""), timeout=60)
                self.assertEqual(p.returncode, want, (reason, p.stdout, p.stderr))

    def test_live_tests_off_the_deploy_path(self):
        self.assertNotIn("tests.test_week11", self.jobs["build"])
        lj = self.jobs["live-tests"]
        self.assertIn("tests.test_week11", lj)
        self.assertEqual(_field(lj, "needs"), "build")
        cond = _field(lj, "if")
        self.assertIn("github.event_name == 'pull_request'", cond)
        self.assertIn("github.event_name == 'workflow_dispatch' && !inputs.fallback", cond)
        self.assertNotIn("schedule", cond)
        self.assertNotIn("push", cond)
        self.assertEqual(_field(lj, "continue-on-error"), "true")
        self.assertNotIn("live-tests", _field(self.jobs["deploy"], "needs"))


# The new-ranks build (owner, 19 Dec 2026). Friday 18 Dec 2026: the scrape landed 10:30 UTC.
RNOW = datetime(2026, 12, 18, 11, 20, tzinfo=UTC)
LANDED = datetime(2026, 12, 18, 10, 30, tzinfo=UTC)
CSV = ("page_type,id,pos,ecr,scrape_date,team\n"
       "weekly-rb,1,RB,1.0,2026-12-18,DAL\n"
       "redraft-wr,2,WR,3.0,2026-12-18,DAL\n"
       "dynasty-te,3,TE,2.0,2026-12-19,DAL\n"    # a page the build doesn't read
       "weekly-qb,4,QB,1.0,2026-12-11,DAL\n")


def _ledger(dates_by_week: dict, season="2026"):
    files = {f"{season}/signals_week_{w:02d}.json": {"ecr": {d: {"first_seen": "x"} for d in ds}}
             for w, ds in dates_by_week.items()}

    def read(path):
        if path == "":
            return [{"name": season, "type": "dir"}, {"name": "README.md", "type": "file"}]
        if path == season:
            return [{"name": n.split("/")[1], "type": "file"} for n in files] + [{"name": "week_15.json", "type": "file"}]
        return files[path]
    return read


class RanksGate(unittest.TestCase):
    def _gate(self, csv_text=CSV, ledger=None, builds=(), landed=LANDED):
        ledger = ledger or _ledger({14: ["2026-12-04", "2026-12-11"], 15: ["2026-12-11"]})

        def get(url, accept="application/vnd.github+json"):
            if url == ci_gate.ECR_URL:
                if isinstance(csv_text, Exception):
                    raise csv_text
                return csv_text.encode()
            raise AssertionError(url)
        with mock.patch.object(ci_gate, "_get", get), mock.patch.object(ci_gate, "_ledger_read", ledger), \
                mock.patch.object(ci_gate, "ranks_landed", lambda: landed), \
                mock.patch.object(ci_gate, "recent_builds", lambda now, recent=None: list(builds)):
            return ci_gate.ranks_gate(RNOW)

    def test_latest_scrape_reads_weekly_and_redraft_pages_only(self):
        self.assertEqual(ci_gate.latest_scrape(CSV), "2026-12-18")
        self.assertIsNone(ci_gate.latest_scrape("page_type,scrape_date\n"))

    def test_ledger_scrape_is_the_newest_of_the_last_two_weeks(self):
        self.assertEqual(ci_gate.ledger_scrape(_ledger({13: ["2026-12-18"], 14: ["2026-12-04"], 15: ["2026-12-11"]})),
                         "2026-12-11")
        self.assertEqual(ci_gate.ledger_scrape(_ledger({15: ["2026-12-11", "2026-12-18"]})), "2026-12-18")

    def test_new_scrape_and_no_build_since_builds_in_full(self):
        build, why = self._gate(builds=[(LANDED - timedelta(hours=6), False)])   # the 04:10 build
        self.assertTrue(build, why)
        self.assertIn("2026-12-18", why)

    def test_same_scrape_already_built_skips(self):
        build, why = self._gate(ledger=_ledger({15: ["2026-12-11", "2026-12-18"]}))
        self.assertFalse(build)
        self.assertIn("already built", why)

    def test_fetch_failure_skips_with_a_log_line(self):
        out = io.StringIO()
        with redirect_stdout(out):
            build, why = self._gate(csv_text=OSError("boom"))
        self.assertFalse(build)
        self.assertIn("ranks file unavailable", out.getvalue())
        self.assertIn("unavailable", why)

    def test_ledger_failure_skips(self):
        def bad(path):
            raise OSError("no ledger")
        out = io.StringIO()
        with redirect_stdout(out):
            build, _ = self._gate(ledger=bad)
        self.assertFalse(build)
        self.assertIn("ledger unavailable", out.getvalue())

    def test_a_build_started_after_the_scrape_and_still_running_skips(self):
        build, why = self._gate(builds=[(LANDED + timedelta(minutes=5), True)])
        self.assertFalse(build)
        self.assertIn("still running", why)

    def test_builds_since_the_scrape_that_never_recorded_it_stop_the_retries(self):
        one = [(LANDED + timedelta(minutes=5), False)]
        self.assertTrue(self._gate(builds=one)[0])     # e.g. a build that read the old cached file
        two = one + [(LANDED + timedelta(minutes=40), False)]
        self.assertFalse(self._gate(builds=two)[0])

    def test_no_commit_time_counts_from_the_scrape_date(self):
        build, _ = self._gate(landed=None, builds=[(datetime(2026, 12, 18, 4, 10, tzinfo=UTC), True)])
        self.assertFalse(build)      # a build of the scrape's day still running
        self.assertTrue(self._gate(landed=None, builds=[(datetime(2026, 12, 17, 22, 10, tzinfo=UTC), True)])[0])

    def test_recent_builds_marks_the_running_ones(self):
        runs = {1: CASES["successful build"][0], 2: CASES["build in progress"][0], 3: CASES["gate-skipped"][0]}
        with mock.patch.object(ci_gate, "_api", FakeAPI(runs)), mock.patch.dict(os.environ, {"GITHUB_RUN_ID": "999"}):
            got = ci_gate.recent_builds(NOW)
        self.assertEqual(sorted(got), [(T, True), (T + timedelta(minutes=1), False)])

    def test_main_writes_a_full_build_for_a_ranks_cron(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d, "out")
            env = {"GATE_SCHEDULE": ci_gate.RANKS_CRONS[0], "GITHUB_OUTPUT": str(out)}
            with mock.patch.dict(os.environ, env), mock.patch.object(ci_gate, "ranks_gate", lambda now: (True, "x")), \
                    redirect_stdout(io.StringIO()):
                ci_gate.main()
            self.assertEqual(out.read_text(), "build=true\nfast=false\nranks=true\n")
            out.unlink()
            with mock.patch.dict(os.environ, env), mock.patch.object(ci_gate, "ranks_gate", lambda now: (False, "x")), \
                    redirect_stdout(io.StringIO()):
                ci_gate.main()
            self.assertEqual(out.read_text(), "build=false\nfast=false\nranks=false\n")

    def test_workflow_carries_the_ranks_crons_and_drops_the_cached_file(self):
        text = WORKFLOW.read_text()
        for c in ci_gate.RANKS_CRONS:
            self.assertIn(f'- cron: "{c}"', text)
            self.assertFalse(c.startswith("10 "))          # the gate job runs only for minutes other than 10
        self.assertIn("GATE_SCHEDULE: ${{ github.event.schedule }}", text)
        self.assertIn("ranks: ${{ steps.gate.outputs.ranks }}", text)
        self.assertIn("if: needs.gate.outputs.ranks == 'true'", text)
        self.assertIn("rm -f .cache/db_fpecr_latest.csv", text)
        # The cache drop sits after the data cache is restored, before the build.
        self.assertLess(text.index("restore-keys: data-"), text.index("rm -f .cache/db_fpecr_latest.csv"))
        self.assertLess(text.index("rm -f .cache/db_fpecr_latest.csv"), text.index("python scripts/build_board.py"))


if __name__ == "__main__":
    unittest.main()
