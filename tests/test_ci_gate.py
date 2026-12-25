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
        import gameclock
        self.assertEqual(ci_gate.FINAL_WINDOW, gameclock.CONFIRM_WAIT)
        self.assertEqual(ci_gate.GAME_LENGTH + ci_gate.FINAL_WINDOW, timedelta(hours=7))

    def test_board_saw_reads_the_deployed_clock(self):
        clock = {"built": _iso(CFIN + timedelta(minutes=8)), "week": 16, "confirmed": [], "unconfirmed": ["KC", "SF"],
                 "clock_final": [], "feed": "sleeper"}
        self.assertIs(ci_gate.board_saw(clock, [GAME], CFIN), False)
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=[], confirmed=["KC", "SF"]), [GAME], CFIN), True)
        self.assertIs(ci_gate.board_saw(dict(clock, unconfirmed=[], clock_final=["KC", "SF"], feed="none"), [GAME], CFIN), True)
        self.assertIs(ci_gate.board_saw(dict(clock, built=_iso(CFIN - timedelta(minutes=5)), unconfirmed=[]), [GAME], CFIN), False)
        self.assertIs(ci_gate.board_saw(dict(clock, week=17, unconfirmed=[]), [GAME], CFIN), True)
        old = {"built": clock["built"], "week": 16, "kickoffs": {}}                    # a board before this change
        self.assertIsNone(ci_gate.board_saw(old, [GAME], CFIN))
        for junk in (None, {}, {"built": "x", "week": 16}, "html", [1]):
            self.assertIsNone(ci_gate.board_saw(junk, [GAME], CFIN))

    def test_feed_status_through_gameclocks_parser(self):
        g = dict(GAME)
        ok = lambda url: [{"status": "in_game", "week": 16, "home": "KC", "away": "SF"}]   # noqa: E731
        self.assertEqual(ci_gate.feed_status({CK: [g]}, ok), {CK: False})
        done = lambda url: [{"status": "complete", "week": 16, "home": "KC", "away": "SF"}]  # noqa: E731
        self.assertEqual(ci_gate.feed_status({CK: [dict(GAME)]}, done), {CK: True})
        unknown = lambda url: [{"status": "weird", "week": 16, "home": "KC", "away": "SF"}]  # noqa: E731
        self.assertEqual(ci_gate.feed_status({CK: [dict(GAME)]}, unknown), {CK: None})
        self.assertEqual(ci_gate.feed_status({CK: [dict(GAME, result="7")]}, ok), {CK: True}, "nflverse confirms")

        def boom(url):
            raise OSError("down")
        for bad in (boom, lambda url: {"a": 1}, lambda url: "<html>", lambda url: None, lambda url: [1, "x", None]):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(ci_gate.feed_status({CK: [dict(GAME)]}, bad), {CK: None})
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
            self.assertEqual(extra, 1, f"flap={flap}: {runs}")
            self.assertTrue(runs[-1][0] >= complete_at)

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


if __name__ == "__main__":
    unittest.main()
