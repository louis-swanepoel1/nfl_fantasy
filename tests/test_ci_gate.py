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



# Confirmed final (registry reports/registry/final_confirmed.jsonl, primary confirmed_after_clock): a game longer
# than 4 h. The grid the registry fixed: moments after kickoff x the feed now x what ran since.
CK = datetime(2026, 12, 27, 21, 25, tzinfo=UTC)          # SF@KC, a Sunday late game
CFIN = CK + ci_gate.GAME_LENGTH
GAME = {"season": "2026", "week": "16", "home_team": "KC", "away_team": "SF", "k": CK}
MOMENTS = [timedelta(hours=3, minutes=59), timedelta(hours=4), timedelta(hours=4, minutes=8),
           timedelta(hours=5, minutes=30), timedelta(hours=6, minutes=59), timedelta(hours=7)]
FEEDS = {"complete": True, "in_game": False, "feed missing": None}
SCENARIOS = ("no run", "run before final", "run after final unconfirmed", "run after final confirmed")


def _cell(moment, feed, scenario):
    """(now, run_starts, status, seen) for one grid cell. A run after the final starts at the 4 h mark (the
    4 h 08 cron in practice) and has finished; seen is what that deployed build saw of the game."""
    now = CK + moment
    runs = {"no run": [], "run before final": [CFIN - timedelta(minutes=30)]}.get(scenario, [CFIN])
    seen = {"run after final unconfirmed": False, "run after final confirmed": True}.get(scenario, False)
    return now, runs, {CK: FEEDS[feed]}, {CK: seen}


def v2_grid(rule) -> tuple[int, int]:
    """(V2, decisions): decisions where a build that saw the game unconfirmed closed its window. rule(now, runs,
    status, seen) -> the window's verdict ("build", "waiting", "pending", "closed", "cap") or None (no window)."""
    v2 = n = 0
    for m in MOMENTS:
        for feed in FEEDS:
            for sc in SCENARIOS:
                verdict = rule(*_cell(m, feed, sc))
                if verdict is None:
                    continue
                n += 1
                v2 += verdict in ("closed", "cap") and sc == "run after final unconfirmed"
    return v2, n


def _before(now, runs, status, seen):
    """claude/stale-final's decide_final: any counted build since the 4 h mark closes the window."""
    build, why = ci_gate.decide_final([CK], now, runs)
    return None if why.startswith("no game") else "build" if build else "closed"


def _after(now, runs, status, seen):
    rows = ci_gate.final_windows([CK], now, runs, status=status, seen=seen)
    return rows[-1][1] if rows else None


def _gate_runs_only(now, runs, status, seen):
    """Diagnostic gate_runs_only (registered, not built): skip while the feed says not complete, else today's rule."""
    rows = ci_gate.final_windows([CK], now, runs, status=status)       # no seen: what the build saw is never read
    return rows[-1][1] if rows else None


class ConfirmedFinalGate(unittest.TestCase):
    def test_v2_grid_before_and_after(self):
        before, after, diag = v2_grid(_before), v2_grid(_after), v2_grid(_gate_runs_only)
        print(f"\nV2 (decisions where an unconfirmed build closes the window): before {before[0]} of {before[1]}, "
              f"after {after[0]} of {after[1]}, gate_runs_only {diag[0]} of {diag[1]}")
        self.assertGreater(before[0], 0)
        self.assertEqual(after[0], 0)
        self.assertEqual((before[1], after[1]), (60, 60))     # 5 moments in the window x 3 feeds x 4 scenarios
        self.assertGreater(diag[0], 0, "reading what the build saw is what closes the gap")

    def test_the_408_build_that_saw_it_unconfirmed_does_not_close_the_window(self):
        now = CFIN + timedelta(minutes=53)
        b = [CFIN + timedelta(minutes=8)]
        self.assertFalse(ci_gate.decide_final([CK], now, b)[0], "before: the 4 h 08 build closed it")
        build, why = ci_gate.decide_final([CK], now, b, status={CK: True}, seen={CK: False})
        self.assertTrue(build, why)
        self.assertIn("unconfirmed", why)

    def test_decision_table_row_by_row(self):
        now, after = CFIN + timedelta(minutes=53), [CFIN + timedelta(minutes=8)]
        D = lambda **kw: ci_gate.final_windows([CK], now, kw.pop("runs", after), **kw)[-1][1]  # noqa: E731
        self.assertEqual(D(status={CK: None}, seen={CK: None}), "closed")             # no feed: today's rule
        self.assertEqual(D(status={CK: None}, runs=[]), "build")
        self.assertEqual(D(status={CK: False}, seen={CK: True}), "waiting")           # not complete: skip, open
        self.assertEqual(D(status={CK: False}, runs=[]), "waiting")
        self.assertEqual(D(status={CK: True}, runs=[]), "build")                      # complete, nothing since
        self.assertEqual(D(status={CK: True}, seen={CK: True}), "closed")             # the build saw it final
        self.assertEqual(D(status={CK: True}, seen={CK: False}), "build")             # saw it unconfirmed
        self.assertEqual(D(status={CK: True}, seen={CK: False}, running=after), "pending")
        self.assertEqual(D(status={CK: True}, seen={CK: False}, runs=[now - timedelta(minutes=20)]), "pending")
        self.assertEqual(D(status={CK: True}, seen={CK: None}), "closed")             # unreadable: never loop
        self.assertEqual(D(status={CK: True}, seen={CK: False}, runs=after + [CFIN + timedelta(minutes=23)]), "cap")
        # Other games in their own windows are decided on their own: one waiting doesn't stop another's build.
        k2 = CK - timedelta(minutes=20)
        build, why = ci_gate.decide_final([CK, k2], now, [], status={CK: False, k2: True})
        self.assertTrue(build, why)
        self.assertFalse(ci_gate.decide_final([CK, k2], now, [], status={CK: False, k2: False})[0])
        # No keywords: exactly the old rule and reasons.
        self.assertEqual(ci_gate.decide_final([CK], now, after),
                         (False, f"a build started at {after[0]:%H:%M} UTC, after a game went final at {CFIN:%H:%M} UTC"))

    def test_clock_constants_cannot_drift(self):
        # The gate's wait-out instant is gameclock's clock final (kickoff + 7 h); its window stays open FINAL_GRACE
        # (30 minutes) longer for the build that shows it (final follow-up, R1).
        import gameclock
        self.assertEqual(ci_gate.WAIT_OUT, gameclock.GAME_LENGTH + gameclock.CONFIRM_WAIT)
        self.assertEqual(ci_gate.WAIT_OUT, timedelta(hours=7))
        self.assertEqual(ci_gate.FINAL_GRACE, timedelta(minutes=30))
        self.assertEqual(ci_gate.FINAL_WINDOW, gameclock.CONFIRM_WAIT + ci_gate.FINAL_GRACE)
        self.assertEqual(ci_gate.GAME_LENGTH + ci_gate.FINAL_WINDOW, timedelta(hours=7, minutes=30))

    def test_board_saw_reads_the_deployed_clock(self):
        clock = {"built": _iso(CFIN + timedelta(minutes=8)), "week": 16, "confirmed": [], "unconfirmed": ["KC", "SF"],
                 "clock_final": [], "feed": "sleeper"}
        self.assertIs(ci_gate.board_saw(clock, [GAME], CFIN), False)
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=[], confirmed=["KC", "SF"]), [GAME], CFIN), True)
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=[], clock_final=["KC", "SF"], feed="none"), [GAME], CFIN), True)
        self.assertIs(ci_gate.board_saw(dict(clock, built=_iso(CFIN - timedelta(minutes=5)), unconfirmed=[]), [GAME], CFIN), False)
        self.assertIs(ci_gate.board_saw(dict(clock, week=17, unconfirmed=[]), [GAME], CFIN), True)
        # Issue 11: the deployed board shows page codes ("LAR", display.page_board), the schedule nflverse's ("LA").
        rams = dict(GAME, home_team="LA", away_team="WAS")
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=["LAR"]), [rams], CFIN), False)
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=[], confirmed=["LAR", "WAS"]), [rams], CFIN), True)
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=[], clock_final=["WSH", "LAR"]), [rams], CFIN), True)
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=[], confirmed=["LA", "WAS"]), [rams], CFIN), True)
        self.assertEqual([nflverse_team(t) for t in ("LAR", "WSH", "JAC", "LA", "KC", None)],
                         ["LA", "WAS", "JAX", "LA", "KC", None])
        self.assertEqual(nflverse_team(display.page_team("LA")), "LA")     # the page's code reads back the same
        old = {"built": clock["built"], "week": 16, "kickoffs": {}}                    # a board before this change
        self.assertIsNone(ci_gate.board_saw(old, [GAME], CFIN))
        for junk in (None, {}, {"built": "x", "week": 16}, "html", [1]):
            self.assertIsNone(ci_gate.board_saw(junk, [GAME], CFIN))

    def test_feed_status_through_gameclocks_parser(self):
        g = dict(GAME)
        ok = lambda url: [{"status": "in_game", "week": 16, "home": "KC", "away": "SF"}]   # noqa: E731
        self.assertEqual(ci_gate.feed_status({CK: [g]}, ok), {CK: (False,)})
        done = lambda url: [{"status": "complete", "week": 16, "home": "KC", "away": "SF"}]  # noqa: E731
        self.assertEqual(ci_gate.feed_status({CK: [dict(GAME)]}, done), {CK: (True,)})
        unknown = lambda url: [{"status": "weird", "week": 16, "home": "KC", "away": "SF"}]  # noqa: E731
        self.assertEqual(ci_gate.feed_status({CK: [dict(GAME)]}, unknown), {CK: (None,)})
        self.assertEqual(ci_gate.feed_status({CK: [dict(GAME, result="7")]}, ok), {CK: (True,)}, "nflverse confirms")

        def boom(url):
            raise OSError("down")
        for bad in (boom, lambda url: {"a": 1}, lambda url: "<html>", lambda url: None, lambda url: [1, "x", None]):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(ci_gate.feed_status({CK: [dict(GAME)]}, bad), {CK: (None,)})
        with redirect_stdout(io.StringIO()):
            look = ci_gate.site_seen({CK: [GAME]}, boom)
            self.assertIsNone(look(CK))

    def test_at_most_one_extra_build_on_the_15_minute_grid(self):
        """A 3 h window, a gated cron every 15 minutes from 4 h 08. A regular build at 4 h 10 saw the game
        unconfirmed; the game ends at 4 h 40 and the feed says complete from 4 h 45. Each build deploys 10 minutes
        after it starts and saw what the feed said when it started (flap: it always saw it unconfirmed)."""
        for flap in (False, True):
            complete_at = CFIN + timedelta(minutes=45)
            runs = [(CFIN + timedelta(minutes=10), False)]       # (start, saw it confirmed)
            extra = 0
            t = CFIN + timedelta(minutes=8)
            while t <= CFIN + ci_gate.FINAL_WINDOW:
                deployed = [r for r in runs if r[0] + timedelta(minutes=10) <= t]
                seen = {CK: deployed[-1][1]} if deployed else {CK: None}
                build, why = ci_gate.decide_final([CK], t, [r[0] for r in runs], status={CK: t >= complete_at}, seen=seen)
                if build:
                    extra += 1
                    runs.append((t, t >= complete_at and not flap))
                t += timedelta(minutes=15)
            # Before kickoff + 7 h one extra build; with flap (every build saw it unconfirmed) the wait-out build at
            # 7 h too (final follow-up R1: MAX_EXTRA doesn't count builds before 7 h), and nothing after it.
            late = [r for r in runs[1:] if r[0] >= CK + ci_gate.WAIT_OUT]
            self.assertEqual(extra - len(late), 1, f"flap={flap}: {runs}")
            self.assertEqual(len(late), 1 if flap else 0, f"flap={flap}: {runs}")
            self.assertTrue(runs[1][0] >= complete_at)

    def test_main_never_raises_when_the_feeds_fail(self):
        import sources
        now = CFIN + timedelta(minutes=53)

        def boom(*a, **k):
            raise OSError("network")

        class F:
            def schedule_all(self):
                return [dict(GAME)]
        for builds in ([], [(CFIN + timedelta(minutes=8), False)]):
            with tempfile.NamedTemporaryFile("r", suffix=".out") as fh, \
                    mock.patch.dict(os.environ, {"GITHUB_OUTPUT": fh.name, "GATE_SCHEDULE": "38 2 * * 1"}), \
                    mock.patch.object(ci_gate, "_get", boom), \
                    mock.patch.object(ci_gate, "recent_builds", lambda now, recent=None: list(builds)), \
                    mock.patch.object(sources, "Fetcher", F), mock.patch.object(sources, "kickoff_utc", lambda g: g["k"]), \
                    mock.patch.object(ci_gate, "datetime", mock.Mock(now=lambda tz=None: now, fromisoformat=datetime.fromisoformat)), \
                    redirect_stdout(io.StringIO()) as out:
                ci_gate.main()
                got = Path(fh.name).read_text()
            self.assertIn("build=true" if not builds else "build=false", got, out.getvalue())
            self.assertIn("unavailable", out.getvalue())




# ---------------------------------------------------------------------------
# Final follow-up (registry reports/registry/final_followup.jsonl, primary waitout_pergame_pageclock, rules R1 and R2):
# a cron-timeline simulator. The real crons parsed from board.yml, expanded for a concrete week and walked in time
# order through the real gate functions, exactly as main() calls them (gate_kickoffs, window_games, feed_status with
# Sleeper's rows, site_seen on the deployed board, decide_any). Regular builds (minute 10) always build; every build
# counts (build_start) and its board's clock is gameclock.board_clock at its start with the feed of that moment; it
# runs RUN_FOR and is on the site DEPLOY after it starts.
# ---------------------------------------------------------------------------
import gameclock  # noqa: E402
from sources import ET, kickoff_utc, nflverse_team  # noqa: E402
import display  # noqa: E402

BASE = "5c185906"                       # main with PR 139: every "before"
RUN_FOR, DEPLOY = timedelta(minutes=8), timedelta(minutes=10)
H = lambda h, m=0: timedelta(hours=h, minutes=m)  # noqa: E731
GL = gameclock.GAME_LENGTH


def wf_crons(text: str | None = None) -> list[tuple[str, bool]]:
    """(cron, gated) from board.yml: regular builds (minute 10) always build, new-ranks crons are left out (they
    run decide_ranks only), every other cron runs the gate."""
    rows = re.findall(r'^\s*- cron: "([^"]+)"', text if text is not None else WORKFLOW.read_text(), re.M)
    return [(c, not c.startswith("10 ")) for c in rows if c not in ci_gate.RANKS_CRONS]


def _cron_sets(cron: str):
    def field(f, lo, hi):
        out = set()
        for part in f.split(","):
            rng, step = (part.split("/") + ["1"])[:2]
            a, b = (lo, hi) if rng == "*" else map(int, rng.split("-")) if "-" in rng else (int(rng), int(rng))
            out |= set(range(a, b + 1, int(step)))
        return out
    mi, h, dom, mon, dow = cron.split()
    assert dom == "*" or dow == "*", f"{cron}: day-of-month and day-of-week both set (cron ORs them)"
    return field(mi, 0, 59), field(h, 0, 23), field(dom, 1, 31), field(mon, 1, 12), field(dow, 0, 6)


def firings(cron: str, t0: datetime, t1: datetime) -> list[datetime]:
    """UTC times the cron fires in [t0, t1)."""
    mi, h, dom, mon, dow = _cron_sets(cron)
    out, day = [], t0.replace(hour=0, minute=0, second=0, microsecond=0)
    while day < t1:
        if day.month in mon and day.day in dom and (day.weekday() + 1) % 7 in dow:
            out += [t for t in (day.replace(hour=a, minute=b) for a in sorted(h) for b in sorted(mi)) if t0 <= t < t1]
        day += timedelta(days=1)
    return out


TEAMS = ["KC", "SF", "BUF", "DEN", "SEA", "LA", "CIN", "IND", "WAS", "MIN", "JAX", "LAC", "GB", "CHI", "PHI", "DAL",
         "NYG", "NYJ"]


def sim_games(kickoffs: list[datetime], n_each: int = 1) -> list[dict]:
    """Schedule rows (nflverse shape, kickoff as ET wall time) for n_each games at each kickoff."""
    out, i = [], 0
    for k in kickoffs:
        for _ in range(n_each):
            et = k.astimezone(ET)
            out.append({"season": "2026", "week": "16", "home_team": TEAMS[i], "away_team": TEAMS[i + 1],
                        "gameday": f"{et:%Y-%m-%d}", "gametime": f"{et:%H:%M}", "game_id": f"g{i}"})
            i += 2
    return out


def simulate(gate, crons, games, complete_at, t0, t1, pre=(), delay=timedelta(0), pooled=False):
    """[(start, kind, clock)] of every build from t0 to t1: kind "gate", "regular" or "pre" (a counted build given in
    pre, e.g. the 4 h 08 build). complete_at {home team: when Sleeper's feed first says complete, or None (never)}.
    delay: how late GitHub starts every cron. pooled: the diagnostic pooled_status (one value per kickoff)."""
    builds = []

    def feed(now):
        return [{"status": "complete" if complete_at.get(g["home_team"]) and now >= complete_at[g["home_team"]]
                 else "in_game", "week": int(g["week"]), "home": g["home_team"], "away": g["away_team"]} for g in games]

    def clock_at(now):
        rows = [dict(g) for g in games]
        gameclock.stamp(rows, "2026", gameclock.sleeper_status(feed(now)))
        return gameclock.board_clock(rows, "2026", 16, now, feed="sleeper")

    events = sorted([(t + delay, gated) for c, gated in crons for t in firings(c, t0, t1)]
                    + [(t, "pre") for t in pre], key=lambda e: e[0])
    for now, gated in events:
        if gated is True:
            runs = [b[0] for b in builds if now - b[0] < ci_gate.RECENT]
            running = [b[0] for b in builds if now < b[0] + RUN_FOR]
            sched = [dict(g) for g in games]
            kos, lasts = gate.gate_kickoffs(sched, kickoff_utc, now)
            confirm, open_games = {}, gate.window_games(sched, kickoff_utc, now)
            if open_games:
                status = gate.feed_status(open_games, lambda url: feed(now))
                if pooled:
                    status = {k: ci_gate._all(list(v)) if isinstance(v, tuple) else v for k, v in status.items()}
                deployed = [b for b in builds if b[0] + DEPLOY <= now]
                board = {"clock": deployed[-1][2]} if deployed else {}
                confirm = {"status": status, "seen": gate.site_seen(open_games, lambda url: board), "running": running}
            with redirect_stdout(io.StringIO()):
                build, _ = gate.decide_any(kos, lasts, now, runs, **confirm)
            if not build:
                continue
        builds.append((now, "gate" if gated is True else "regular" if gated is False else "pre", clock_at(now)))
    return builds


def saw_final(clock, teams) -> bool:
    return set(teams) <= set(clock["confirmed"]) | set(clock["clock_final"])


def base_gate():
    """The base's ci_gate (git show BASE) and its board.yml crons, or None when git can't show it."""
    import importlib.util
    try:
        src = subprocess.run(["git", "show", f"{BASE}:scripts/ci_gate.py"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout
        yml = subprocess.run(["git", "show", f"{BASE}:.github/workflows/board.yml"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    d = Path(tempfile.mkdtemp())
    (d / "ci_gate_base.py").write_text(src)
    spec = importlib.util.spec_from_file_location("ci_gate_base", d / "ci_gate_base.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, wf_crons(yml)


# Night, Saturday and holiday slots (registry F1), the 2026 kickoffs (UTC); Sunday early and late (the optional
# wait-out crons) after them.
NIGHT_SLOTS = [
    ("Thu night", datetime(2026, 12, 4, 1, 15, tzinfo=UTC)),
    ("Sun night", datetime(2026, 12, 7, 1, 20, tzinfo=UTC)),
    ("Mon night", datetime(2026, 12, 8, 1, 15, tzinfo=UTC)),
    ("EDT Thu night", datetime(2026, 9, 18, 0, 15, tzinfo=UTC)),
    ("EDT Thu night 2027", datetime(2027, 11, 5, 0, 15, tzinfo=UTC)),
    ("EDT Sun night", datetime(2026, 9, 21, 0, 20, tzinfo=UTC)),
    ("EDT Mon night", datetime(2026, 9, 22, 0, 15, tzinfo=UTC)),
    ("Sat night 01:20", datetime(2026, 12, 20, 1, 20, tzinfo=UTC)),
    ("Sat night 01:00", datetime(2026, 12, 27, 1, 0, tzinfo=UTC)),
    ("Sat night 3 Jan", datetime(2027, 1, 3, 1, 0, tzinfo=UTC)),
    ("Christmas late 21:30", datetime(2026, 12, 25, 21, 30, tzinfo=UTC)),
    ("Christmas night 01:15", datetime(2026, 12, 26, 1, 15, tzinfo=UTC)),
    ("Sat 26 Dec late 21:30", datetime(2026, 12, 26, 21, 30, tzinfo=UTC)),
    ("Sat 2 Jan late 21:30", datetime(2027, 1, 2, 21, 30, tzinfo=UTC)),
]
SUNDAY_SLOTS = [
    ("Sun early", datetime(2026, 12, 6, 18, 0, tzinfo=UTC)),
    ("Sun late 21:05", datetime(2026, 12, 6, 21, 5, tzinfo=UTC)),
    ("Sun late 21:25", datetime(2026, 12, 6, 21, 25, tzinfo=UTC)),
    ("EDT Sun early", datetime(2026, 9, 20, 17, 0, tzinfo=UTC)),
    ("EDT Sun late 20:05", datetime(2026, 9, 20, 20, 5, tzinfo=UTC)),
    ("EDT Sun late 20:25", datetime(2026, 9, 20, 20, 25, tzinfo=UTC)),
]


def f1(gate, crons, k, complete=None, pre=(H(4, 8),), delay=timedelta(0)):
    """F1 on one slot: a long game at k; complete: offset at which the feed says complete (None: never); pre: counted
    builds (offsets) that saw it unconfirmed. Returns (the first build that saw it final: (offset, kind) or None,
    the gate builds as offsets)."""
    games = sim_games([k])
    b = simulate(gate, crons, games, {games[0]["home_team"]: k + complete if complete else None}, k + H(3, 30),
                 k + H(8, 30), pre=[k + p for p in pre], delay=delay)
    teams = [games[0]["home_team"], games[0]["away_team"]]
    first = next(((t - k, kind) for t, kind, c in b if t >= k + GL and saw_final(c, teams)), None)
    return first, [t - k for t, kind, _ in b if kind == "gate"]


def next_regular(k, after=H(7)) -> timedelta:
    regs = [c for c, gated in wf_crons() if not gated]
    return min(t for c in regs for t in firings(c, k + after, k + timedelta(days=3))) - k


def f2(gate, crons, k, pooled=False, delay=timedelta(0)):
    """F2: 9 games at k, 8 complete in the feed by 3 h 30, one from 4 h 45. (a) first build that saw the 8 final,
    (b) the build that saw the long game final, (c) gate builds in the window (offsets)."""
    games = sim_games([k], 9)
    done = {g["home_team"]: k + H(3, 30) for g in games[1:]}
    done[games[0]["home_team"]] = k + H(4, 45)
    b = simulate(gate, crons, games, done, k + H(3, 30), k + H(8), delay=delay, pooled=pooled)
    eight = [t for g in games[1:] for t in (g["home_team"], g["away_team"])]
    long_ = [games[0]["home_team"], games[0]["away_team"]]
    a = next((t - k for t, _, c in b if saw_final(c, eight)), None)
    bb = next((t - k for t, _, c in b if saw_final(c, long_)), None)
    return a, bb, [t - k for t, kind, _ in b if kind == "gate"]


def _hm(d) -> str:
    if d is None:
        return "none"
    m = int(d.total_seconds() // 60)
    return f"{m // 60} h {m % 60:02d}"


# board.yml's monthly minutes before PR 139: ~1,425 (~1,525 Sep-Nov) + post-game builds (+117 Sep, +202 Oct, +190 Nov,
# +163 Dec, +70 Jan) + weekly training ~175.
BOARD_YML_MINUTES = {"Sep": 1817, "Oct": 1902, "Nov": 1890, "Dec": 1763, "Jan": 1670}


def WF_ROWS():  # noqa: N802
    """(cron, the rest of its line) for every cron in board.yml."""
    return re.findall(r'^\s*- cron: "([^"]+)"(.*)$', WORKFLOW.read_text(), re.M)


def month_stops(crons, gated_only=True) -> dict[str, int]:
    """Gated cron firings per month of the 2026 season (Sep 2026 - Jan 2027): ~1 minute each when it stops in the gate."""
    out = {}
    for y, m in ((2026, 9), (2026, 10), (2026, 11), (2026, 12), (2027, 1)):
        t0 = datetime(y, m, 1, tzinfo=UTC)
        t1 = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=UTC)
        out[f"{t0:%b}"] = sum(len(firings(c, t0, t1)) for c, gated in crons if gated or not gated_only)
    return out


class FinalFollowUp(unittest.TestCase):
    """Final follow-up (owner, 25 Dec 2026: "If we found something that could improve or could be helpful, it should
    be implemented regardless of when it's necessary"): R1 a build at kickoff + 7 h when the feed never says complete;
    R2 status per game on a shared kickoff (registry reports/registry/final_followup.jsonl, primary
    waitout_pergame_pageclock)."""
    CRONS = None

    @classmethod
    def setUpClass(cls):
        cls.CRONS = wf_crons()

    # R1 -----------------------------------------------------------------
    def test_f1_a_feed_that_never_says_complete_gets_one_build_by_7_h_30(self):
        for name, k in NIGHT_SLOTS:
            for delay in (timedelta(0), timedelta(minutes=15)):
                for pre in ((H(4, 8),), (H(4, 8), H(4, 23))):      # two builds that saw it unconfirmed: the old cap
                    first, gates = f1(ci_gate, self.CRONS, k, pre=pre, delay=delay)
                    tag = f"{name} delay {delay} pre {[_hm(p) for p in pre]}"
                    self.assertEqual(len(gates), 1, f"{tag}: gate builds {[_hm(g) for g in gates]}")
                    self.assertTrue(H(7) <= gates[0] <= H(7, 30), f"{tag}: built at {_hm(gates[0])}")
                    self.assertEqual(first, (gates[0], "gate"), tag)       # it shows the clock's final; nothing after

    def test_f1_a_feed_that_turns_complete_at_6_h_50(self):
        for name, k in NIGHT_SLOTS:
            first, gates = f1(ci_gate, self.CRONS, k, complete=H(6, 50))
            self.assertEqual(len(gates), 1, f"{name}: {[_hm(g) for g in gates]}")
            self.assertIsNotNone(first, name)
            self.assertLessEqual(first[0], H(7, 30), name)

    def test_f1_sunday_slots_get_their_wait_out_build(self):
        # Sunday early and late (added within the minutes): the first build that shows the clock's final is by
        # 7 h 30; the 21:05 game's is the 04:10 regular build (7 h 05). At most one gate build.
        for name, k in SUNDAY_SLOTS:
            first, gates = f1(ci_gate, self.CRONS, k)
            self.assertIsNotNone(first, name)
            self.assertTrue(H(7) <= first[0] <= H(7, 30), f"{name}: {first}")
            self.assertLessEqual(len(gates), 1, name)

    def test_wait_out_decision_rows(self):
        k = CK
        fin, wo = k + ci_gate.GAME_LENGTH, k + ci_gate.WAIT_OUT
        D = lambda now, runs, **kw: ci_gate.final_windows([k], now, runs, **kw)[-1][1]  # noqa: E731
        early = [fin + H(0, 8)]
        not_done = {k: (False,)}
        self.assertEqual(D(wo - H(0, 1), early, status=not_done, seen={k: False}), "waiting")
        self.assertEqual(D(wo, early, status=not_done, seen={k: False}), "build")       # 7 h: not complete = no feed
        self.assertEqual(D(wo + H(0, 29), early, status=not_done, seen={k: False}), "build")
        self.assertEqual(ci_gate.final_windows([k], wo + H(0, 31), early, status=not_done), [], "window shut at 7 h 30")
        self.assertEqual(D(wo + H(0, 5), early, status=not_done, seen={k: True}), "closed")   # saw it final: F0
        self.assertEqual(D(wo + H(0, 5), early, status={k: True}, seen={k: True}), "closed")
        self.assertEqual(D(wo + H(0, 5), early, status=not_done, seen={k: None}), "closed")   # unreadable: today's rule
        self.assertEqual(D(wo + H(0, 5), [], status=not_done), "build")
        two = early + [fin + H(0, 23)]                    # the old cap: MAX_EXTRA ignores builds before 7 h
        self.assertEqual(D(wo - H(0, 30), two, status={k: True}, seen={k: False}), "cap")
        self.assertEqual(D(wo + H(0, 5), two, status={k: True}, seen={k: False}), "build")
        late = early + [wo + H(0, 5)]
        self.assertEqual(D(wo + H(0, 15), late, status=not_done, seen={k: False}), "pending")
        self.assertEqual(D(wo + H(0, 20), late, status=not_done, seen={k: False}, running=[wo + H(0, 5)]), "pending")
        self.assertEqual(D(wo + H(0, 29), [wo + H(0, 1)], status=not_done, seen={k: False}), "closed")  # never a loop
        # Review B1: "pending" counts only builds since the 7 h mark. One started at 6 h 50 and still running (or
        # not yet deployed) must not make the 7 h cron skip, or a feed that never says complete gets no build.
        before = early + [wo - H(0, 10)]
        self.assertEqual(D(wo + H(0, 5), before, status=not_done, seen={k: False}, running=[wo - H(0, 10)]), "build")
        self.assertEqual(D(wo + H(0, 5), before, status=not_done, seen={k: False}), "build")
        build, why = ci_gate.decide_final([k], wo + H(0, 5), early, status=not_done, seen={k: False})
        self.assertTrue(build)
        self.assertIn("the wait ran out", why)

    def test_the_gates_wait_out_is_the_clocks_final(self):
        k = CK
        self.assertEqual(gameclock.state(k, k + H(6, 59), False), gameclock.LIVE)
        self.assertEqual(gameclock.state(k, k + H(7), False), gameclock.FINAL)
        self.assertEqual(ci_gate.WAIT_OUT, gameclock.GAME_LENGTH + gameclock.CONFIRM_WAIT)
        games = sim_games([k])
        rows = [dict(games[0], sleeper_status="in_game")]
        self.assertEqual(gameclock.board_clock(rows, "2026", 16, k + ci_gate.WAIT_OUT)["clock_final"],
                         sorted([games[0]["home_team"], games[0]["away_team"]]))
        self.assertIn(games[0]["home_team"], gameclock.board_clock(rows, "2026", 16, k + H(6, 59))["unconfirmed"])
        self.assertEqual(ci_gate.final_windows([k], k + ci_gate.WAIT_OUT - H(0, 1), [], status={k: False})[-1][1],
                         "waiting")
        self.assertEqual(ci_gate.final_windows([k], k + ci_gate.WAIT_OUT, [], status={k: False})[-1][1], "build")

    # R2 -----------------------------------------------------------------
    def test_f2_one_long_game_does_not_hold_back_the_other_early_games(self):
        for k in (datetime(2026, 12, 6, 18, 0, tzinfo=UTC), datetime(2026, 9, 20, 17, 0, tzinfo=UTC)):
            a, b, gates = f2(ci_gate, self.CRONS, k)
            self.assertLessEqual(a, H(4, 30), f"{k}: the 8 games' build at {_hm(a)}")
            self.assertLessEqual(b, H(5, 30), f"{k}: the long game's build at {_hm(b)}")
            self.assertLessEqual(len(gates), 2, f"{k}: {[_hm(g) for g in gates]}")

    def test_f2_sunday_early_meets_4_h_30_with_a_15_minute_cron_delay(self):
        # Fix round: the 22:08 cron (EST; EDT 17:00 has the all-year 21:08). Before it, 22:23 + 15 = 4 h 38.
        for k in (datetime(2026, 12, 6, 18, 0, tzinfo=UTC), datetime(2026, 11, 8, 18, 0, tzinfo=UTC),
                  datetime(2027, 1, 3, 18, 0, tzinfo=UTC), datetime(2026, 9, 20, 17, 0, tzinfo=UTC)):
            a, b, gates = f2(ci_gate, self.CRONS, k, delay=timedelta(minutes=15))
            self.assertIsNotNone(a, f"{k}")
            self.assertLessEqual(a, H(4, 30), f"{k}: the 8 games' build at {_hm(a)}")
            self.assertLessEqual(len(gates), 2, f"{k}: {[_hm(g) for g in gates]}")

    def test_the_2208_cron_is_a_no_op_when_nothing_is_due(self):
        # A Sunday 22:08 with no game at 18:00 (only later kickoffs, or none this week): no build, no fetch.
        now = datetime(2026, 12, 6, 22, 8, tzinfo=UTC)
        self.assertTrue(any(t == now for c, g in self.CRONS if g for t in firings(c, now, now + H(0, 1))))
        later = [datetime(2026, 12, 6, 21, 5, tzinfo=UTC), datetime(2026, 12, 7, 1, 20, tzinfo=UTC)]
        for kos in ([], later):
            build, why = ci_gate.decide_any(kos, [], now, [])
            self.assertFalse(build, why)
        # ... and an 18:00 game already built after its 4 h mark closes the window.
        k = datetime(2026, 12, 6, 18, 0, tzinfo=UTC)
        build, why = ci_gate.decide_any([k], [], now, [k + H(4, 1)], status={k: (True,)}, seen={k: True})
        self.assertFalse(build, why)

    def test_per_game_decision_rows(self):
        k, fin = CK, CFIN
        D = lambda now, runs, st, **kw: ci_gate.final_windows([k], now, runs, status={k: st}, **kw)[-1]  # noqa: E731
        self.assertEqual(D(fin + H(0, 23), [], (True, False, True))[1], "build")       # one still on: the rest build
        self.assertIn("1 of 3 still on", D(fin + H(0, 23), [], (True, False, True))[2])
        self.assertEqual(D(fin + H(0, 23), [], (None, False))[1], "build")             # no feed for one: the clock
        self.assertEqual(D(fin + H(0, 23), [], (False, False))[1], "waiting")          # every game still on
        ran = [fin + H(0, 23)]
        self.assertEqual(D(fin + H(0, 53), ran, (True, False, True), seen={k: False})[1], "waiting")
        self.assertEqual(D(fin + H(0, 53), ran, (True, True, True), seen={k: False})[1], "build")   # the one extra
        self.assertEqual(D(fin + H(0, 53), ran, (True, True, True), seen={k: True})[1], "closed")
        self.assertEqual(D(fin + H(1, 23), ran + [fin + H(0, 53)], (True, True, True), seen={k: False})[1], "cap")
        self.assertEqual(D(fin + H(0, 53), ran, (True, False), seen={k: None})[1], "closed")    # unreadable
        self.assertEqual(D(fin + H(0, 33), ran, (True, False), seen={k: False})[1], "pending")
        g2 = dict(GAME, home_team="BUF", away_team="DEN")
        self.assertEqual(ci_gate.feed_status({k: [dict(GAME), g2]}, lambda url: [
            {"status": "complete", "week": 16, "home": "KC", "away": "SF"},
            {"status": "in_game", "week": 16, "home": "BUF", "away": "DEN"}]), {k: (True, False)})

    # F0 -----------------------------------------------------------------
    def test_f0_a_normal_week_builds_once_per_kickoff(self):
        slots = NIGHT_SLOTS + SUNDAY_SLOTS + [("Sun late", None)]
        for name, k in slots:
            kos = [k] if k else [datetime(2026, 12, 6, 21, 5, tzinfo=UTC), datetime(2026, 12, 6, 21, 25, tzinfo=UTC)]
            games = sim_games(kos, 3)
            b = simulate(ci_gate, self.CRONS, games, {g["home_team"]: kickoff_utc(g) + H(3, 30) for g in games},
                         kos[0] + H(3, 30), kos[-1] + H(8, 30))
            gates = [(t, c) for t, kind, c in b if kind == "gate"]
            self.assertEqual(len(gates), 1, f"{name}: {[(_hm(t - kos[0])) for t, _ in gates]}")
            teams = [x for g in games for x in (g["home_team"], g["away_team"])]
            self.assertTrue(saw_final(gates[0][1], teams), name)

    # The workflow --------------------------------------------------------
    def test_every_night_slot_has_a_wait_out_cron(self):
        gated = [c for c, g in self.CRONS if g]
        for name, k in NIGHT_SLOTS + SUNDAY_SLOTS:
            if name == "Sun late 21:05":     # the 04:10 regular build is at 7 h 05
                regs = [c for c, g in self.CRONS if not g]
                self.assertTrue(any(firings(c, k + H(7), k + H(7, 21)) for c in regs), name)
                continue
            self.assertTrue(any(firings(c, k + H(7), k + H(7, 21)) for c in gated), f"{name}: no cron at 7 h 00-7 h 20")

    def test_2027_daylight_time_into_november_has_its_crons(self):
        # US daylight time ran to 7 Nov in 2027: the Sun 31 Oct games end on Mon 1 Nov UTC, the Mon 1 Nov game on
        # Tue 2 Nov, all EDT; the Sun 7 Nov games are EST. Every slot needs a gated cron in its final window
        # (kickoff + 4 h to 4 h 30) and a cron at its wait-out (7 h 00-7 h 21; Sun late 21:05 is the 04:10 build).
        rows = [("2027-10-31", "13:00"), ("2027-10-31", "16:05"), ("2027-10-31", "16:25"), ("2027-10-31", "20:20"),
                ("2027-11-01", "20:15"), ("2027-11-04", "20:15"),
                ("2027-11-07", "13:00"), ("2027-11-07", "16:05"), ("2027-11-07", "16:25"), ("2027-11-07", "20:20"),
                ("2027-11-08", "20:15"), ("2027-11-11", "20:15")]
        gated = [c for c, g in self.CRONS if g]
        every = [c for c, _ in self.CRONS]
        for day, et in rows:
            k = kickoff_utc({"gameday": day, "gametime": et})
            tag = f"{day} {et} ET ({k:%a %d %b %H:%M} UTC)"
            self.assertTrue(any(firings(c, k + H(4), k + H(4, 31)) for c in gated), f"{tag}: no gated cron at 4 h")
            self.assertTrue(any(firings(c, k + H(7), k + H(7, 21)) for c in every), f"{tag}: no cron at 7 h")
        self.assertEqual(kickoff_utc({"gameday": "2027-11-01", "gametime": "20:15"}),
                         datetime(2027, 11, 2, 0, 15, tzinfo=UTC))           # EDT, as the test means
        self.assertEqual(kickoff_utc({"gameday": "2027-11-07", "gametime": "13:00"}),
                         datetime(2027, 11, 7, 18, 0, tzinfo=UTC))           # EST

    def test_sunday_early_has_the_per_game_crons(self):
        gated = [c for c, g in self.CRONS if g]
        for k in (datetime(2026, 12, 6, 18, 0, tzinfo=UTC), datetime(2026, 9, 20, 17, 0, tzinfo=UTC)):
            for lo, hi in ((H(4, 45), H(5)), (H(5, 15), H(5, 30))):
                self.assertTrue(any(firings(c, k + lo, k + hi) for c in gated), f"{k}: no gated cron {lo}-{hi}")

    def test_new_crons_fit_the_minutes(self):
        # board.yml's estimate before PR 139 (regular + windows + post-game builds + training), its long-game crons
        # ("long"), and this follow-up's ("wait-out", "per game"), at ~1 minute a gate stop: at most 1,975 a month.
        stops = {tag: month_stops([(c, True) for c, rest in WF_ROWS() if tag in rest])
                 for tag in ("long", "wait-out", "per game")}
        total = {m: BOARD_YML_MINUTES[m] + sum(stops[t][m] for t in stops) for m in BOARD_YML_MINUTES}
        print(f"\nGate stops per month: long-game (PR 139) {stops['long']}, wait-out {stops['wait-out']}, per game "
              f"{stops['per game']}; total minutes {total}")
        self.assertLessEqual(max(total.values()), 1975, total)
        # Fix round (25 Dec 2026): the EDT wait-out lines run into November (2027's daylight time) and Sunday early
        # gained 22:08 EST: Nov 37 -> 61 stops (total 1,946 -> 1,970). The repo is public, so the minutes are free; the 1,975 bar holds.
        self.assertTrue(all(stops["wait-out"][m] + stops["per game"][m] <= 65 for m in total), stops)

    def test_before_and_after_report(self):
        """The same timelines on the base (git show 5c185906) and the diagnostics crons_only, pooled_status."""
        base = base_gate()
        if base is None:
            self.skipTest(f"git can't show {BASE} here")
        bmod, bcrons = base
        lines = ["F1 (feed never complete, a 4 h 08 build saw it unconfirmed): first build that shows it final"]
        for name, k in NIGHT_SLOTS + SUNDAY_SLOTS:
            before, _ = f1(bmod, bcrons, k)
            only, _ = f1(bmod, self.CRONS, k)
            after, gates = f1(ci_gate, self.CRONS, k)
            nxt = next_regular(k)
            lines.append(f"  {name:22} before {_hm(before[0]) if before else 'no gate build'} (next regular "
                         f"{_hm(nxt)}), crons_only {_hm(only[0]) if only else 'none'}, after {_hm(after[0])} "
                         f"{after[1]} ({len(gates)} gate)")
            if name in dict(NIGHT_SLOTS):
                self.assertIsNone(only if only is None or only[0] >= nxt else only, f"crons_only {name}")
                self.assertTrue(before is None or before[0] >= nxt, name)
        for k in (datetime(2026, 12, 6, 18, 0, tzinfo=UTC), datetime(2026, 9, 20, 17, 0, tzinfo=UTC)):
            for d in (timedelta(0), timedelta(minutes=15)):
                b, p, a = f2(bmod, bcrons, k, delay=d), f2(ci_gate, self.CRONS, k, pooled=True, delay=d), \
                    f2(ci_gate, self.CRONS, k, delay=d)
                lines.append(f"F2 {k:%a %d %b %H:%M} delay {d}: before a {_hm(b[0])} b {_hm(b[1])} ({len(b[2])} gate); "
                             f"pooled_status a {_hm(p[0])} b {_hm(p[1])} ({len(p[2])}); after a {_hm(a[0])} b "
                             f"{_hm(a[1])} ({len(a[2])})")
            self.assertGreater(f2(bmod, bcrons, k)[0], H(5, 30), "before: the 8 games wait for the long one")
            self.assertGreater(f2(ci_gate, self.CRONS, k, pooled=True)[0], H(4, 30), "pooled_status: the same")
        print("\n" + "\n".join(lines))


OTHERS_WF = ROOT / ".github" / "workflows" / "others.yml"
# Board parity round 2 (test 8): builds a month that reach the build step besides the regular crons, from round 1's
# saved runs (scripts/dev/parity/minutes.py: fast builds est. at most 36.3 a month; 118 pushes to main in 29 days).
PARITY_GATED_BUILDS = 37
PARITY_PUSHES = 127


def others_minutes_a_month() -> dict[str, int]:
    """Runner minutes the others workflow adds a month: one run per build that reaches the build step
    (every regular cron, the gated builds, pushes to main), at OTHERS_RUN_MIN minutes each (billed rounding)."""
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "parity"))
    import deploy_lag
    regular = [c for c, _ in WF_ROWS() if c.startswith("10 ")]
    out = {}
    for name, (y, m) in zip(("Sep", "Oct", "Nov", "Dec", "Jan"), ((2026, 9), (2026, 10), (2026, 11), (2026, 12), (2027, 1))):
        t0 = datetime(y, m, 1, tzinfo=UTC)
        t1 = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=UTC)
        builds = sum(len(firings(c, t0, t1)) for c in regular) + PARITY_GATED_BUILDS + PARITY_PUSHES
        out[name] = builds * deploy_lag.OTHERS_RUN_MIN
    return out


class BoardParity(unittest.TestCase):
    """Board parity round 2 (reports/board_parity.md 3.2 tests 1, 6, 8 and the second deploy's guard; owner,
    29 Dec 2026: "Same look, same schedule (Recommended)", "Two publishes (Recommended)")."""

    def setUp(self):
        self.board = WORKFLOW.read_text()
        self.assertTrue(OTHERS_WF.exists(), "no others workflow")
        self.others = OTHERS_WF.read_text()

    def test_every_build_builds_every_board(self):
        # Every board.yml run that ends (any trigger) starts the others workflow; it builds whenever the owner's
        # board was built, with an unconditional budget: no cron, slot or input decides it.
        self.assertRegex(self.others, r"workflow_run:\n\s+workflows: \[\"Build board and deploy Pages\"\]\n\s+types: \[completed\]")
        on = self.others[self.others.index("workflow_run:"):self.others.index("workflow_call:")]
        self.assertNotIn("branches", on)
        line = next(ln for ln in self.others.splitlines() if "OTHER_TEAMS_BUDGET:" in ln)
        self.assertRegex(line, r'OTHER_TEAMS_BUDGET: "\d+"$')
        self.assertIn("scripts/build_board.py --others-only", self.others)
        # The owner's step no longer has a budget expression: it builds the owner's board only, on the shared path.
        self.assertNotIn("OTHER_TEAMS_BUDGET", self.board)
        self.assertIn("python scripts/build_board.py --owner-only", self.board)
        # Pull requests run it too (no deploy), so CI measures it.
        m = re.search(r"\n  others:\n((?:    .*\n|\n)+)", self.board)
        self.assertIsNotNone(m, "board.yml's pull-request others job")
        self.assertIn("uses: ./.github/workflows/others.yml", m.group(1))
        self.assertIn("needs: build", m.group(1))
        self.assertIn("github.event_name == 'pull_request'", m.group(1))

    def test_a_failed_side_job_never_skips_the_others(self):
        # A board.yml run can end 'failure' while the owner's board deployed (numpy-tests on a push, a fail-open slot
        # job on a schedule run). The others still build: the check job never filters on the run's conclusion, it
        # asks others_gate.py whether the build job succeeded (and the deploy gate whether the deploy did).
        check = re.search(r"\n  check:\n((?:    .*\n|\n)+)", self.others).group(1)
        self.assertNotIn("workflow_run.conclusion", check)
        self.assertIn("others_gate.py built", check)

    def test_owner_is_deployed_before_the_others_are_built(self):
        # board.yml: one build step for the owner, then the deploy job, unchanged (needs: build only).
        self.assertNotIn("--others-only", self.board)
        dep = re.search(r"\n  deploy:\n((?:    .*\n|\n)+)", self.board).group(1)
        self.assertIn("needs: build\n", dep)
        self.assertIn("actions/deploy-pages@v4", dep)
        # others.yml starts only after a board.yml run completed (its deploy done), builds, then deploys a second time.
        self.assertIn("types: [completed]", self.others)
        i_build = self.others.index("scripts/build_board.py --others-only")
        i_deploy = self.others.index("actions/deploy-pages@v4")
        self.assertLess(i_build, i_deploy)
        self.assertIn("scripts/others_gate.py", self.others[i_build:i_deploy])

    def test_minutes_count_the_other_boards_on_every_build(self):
        total = others_minutes_a_month()
        worst = max(total.values())
        m = re.search(r"Other teams' boards \(others\.yml\)[^\n]*?~([\d,]+) runner minutes", self.board)
        self.assertIsNotNone(m, "board.yml's header note on the others' minutes")
        self.assertEqual(int(m.group(1).replace(",", "")), worst, total)

    def test_second_deploy_never_replaces_a_newer_owner_board(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import others_gate as OG

        def run(n, status="completed", conclusion="success"):
            return {"id": 1000 + n, "run_number": n, "status": status, "conclusion": conclusion,
                    "head_branch": "main", "event": "schedule"}

        def job(name, status="completed", conclusion="success"):
            return {"name": name, "status": status, "conclusion": conclusion}
        mine_ok = [job("gate", conclusion="skipped"), job("build"), job("deploy")]
        cases = [
            ("no newer run", [run(5)], {1005: mine_ok}, "deploy"),
            ("owner's deploy failed", [run(5)], {1005: [job("build"), job("deploy", conclusion="failure")]}, "skip"),
            ("newer build running", [run(5), run(6, "in_progress", None)],
             {1005: mine_ok, 1006: [job("build", "in_progress", None)]}, "skip"),
            ("newer owner deployed", [run(5), run(6)], {1005: mine_ok, 1006: [job("build"), job("deploy")]}, "skip"),
            ("newer run stopped in the gate", [run(5), run(6)],
             {1005: mine_ok, 1006: [job("gate"), job("build", conclusion="skipped"), job("deploy", conclusion="skipped")]},
             "deploy"),
            ("newer run still in its gate", [run(5), run(6, "in_progress", None)],
             {1005: mine_ok, 1006: [job("gate", "in_progress", None), job("build", "queued", None)]}, "wait"),
            ("newer run queued, no jobs yet", [run(5), run(6, "queued", None)], {1005: mine_ok, 1006: []}, "wait"),
            ("older run running", [run(4, "in_progress", None), run(5)],
             {1004: [job("build", "in_progress", None)], 1005: mine_ok}, "deploy"),
            ("newer pull request", [run(5), dict(run(6, "in_progress", None), head_branch="x", event="pull_request")],
             {1005: mine_ok, 1006: [job("build", "in_progress", None)]}, "deploy"),
        ]
        for why, runs, jobs, want in cases:
            got, said = OG.decide(1005, runs, lambda rid: jobs.get(rid, []))
            self.assertEqual(got, want, f"{why}: {said}")
        # Any API failure: no second deploy (the next build's others publish).
        def broken(rid):
            raise OSError("api down")
        self.assertEqual(OG.decide(1005, [run(5), run(6)], broken)[0], "skip")
        # The workflow deploys only on the guard's word.
        dep = self.others[self.others.index("actions/deploy-pages@v4") - 400:self.others.index("actions/deploy-pages@v4")]
        self.assertIn("deploy == 'true'", dep)


if __name__ == "__main__":
    unittest.main()
