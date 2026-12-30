"""The browser smoke tests' split and runner (faster smoke, owner 30 Dec 2026: "speed up the browser test before his
deploy ... Never skip, disable or weaken a test"; reports/faster_smoke_timing.md). Offline: no browser, no network,
no numpy.

- tests/smoke_split.py: guard and breaks partition every test of tests.test_page and tests.test_week_timing_page;
  the tests that read the build's output and the core renders are guards; a test is marked @on_purpose exactly when
  it reaches a deliberate break (run_smoke, run_timing) and never a passing render (render, ok, or an asserted
  returncode 0), so unmarking a break or marking a guard fails here.
- board.yml: the build job runs the guard set over both modules with REQUIRE_BROWSER=1 after the build and before
  the site is uploaded; the smoke-breaks job runs the breaks set over the same modules on every pull request and
  push, with the same browser install, and nothing on the deploy path waits for it.
- tests/run_smoke.py on synthetic modules: counts, selects, runs setUpClass once per worker, and exits nonzero on a
  failure, an error, a setUpClass error, a worker that dies or an empty selection.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]

import smoke_split  # noqa: E402
import run_smoke  # noqa: E402
import test_train_workflow as ttw  # noqa: E402  (the YAML-subset reader CI uses without PyYAML)

MODULES = ("tests.test_page", "tests.test_week_timing_page")
FILES = {"tests.test_page": ROOT / "tests" / "test_page.py",
         "tests.test_week_timing_page": ROOT / "tests" / "test_week_timing_page.py"}
BOARD = ROOT / ".github" / "workflows" / "board.yml"
GUARD_CMD = "python tests/run_smoke.py --set guard --workers 0 " + " ".join(MODULES)
BREAKS_CMD = "python tests/run_smoke.py --set breaks --workers 0 " + " ".join(MODULES)
# Must run before the deploy: they read the build's output (data/board.json, PAGE_BOARDS) or are the core renders.
NAMED_GUARDS = ("test_live_board_if_built", "test_lineup_starts_on_the_first_screen_on_every_built_board",
                "test_full_board", "test_sparse_board", "test_waivers_failed_board")
BREAK_CALLS = {"run_smoke", "run_timing"}          # a smoke run whose result the test reads (it may fail)
PASS_CALLS = {"render", "ok"}                      # a smoke run asserted to pass
PASS_ASSERT = re.compile(r"assertEqual\(\s*\w+\.returncode\s*,\s*0\s*[,)]")


def structural() -> dict:
    """{test id: (marked, reaches a break, reaches a passing render)} read from the two files' source (no import)."""
    out = {}
    for mod, path in FILES.items():
        src = path.read_text()
        tree = ast.parse(src)
        for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
            meths = {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}

            def calls(node):
                got = set()
                for n in ast.walk(node):
                    if isinstance(n, ast.Call):
                        f = n.func
                        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in ("self", "cls"):
                            got.add(f.attr)
                        elif isinstance(f, ast.Name):
                            got.add(f.id)
                return got

            def reach(name, seen):
                """Names reached from a method (same-class helpers followed; render and ok not entered)."""
                if name in seen:
                    return set(), False
                seen.add(name)
                if name in PASS_CALLS or name not in meths:
                    return {name}, False
                names, asserted = {name}, bool(PASS_ASSERT.search(ast.get_source_segment(src, meths[name]) or ""))
                for c in calls(meths[name]):
                    n2, a2 = reach(c, seen)
                    names |= n2
                    asserted = asserted or a2
                return names, asserted

            for name, m in meths.items():
                if not name.startswith("test_"):
                    continue
                marked = any(isinstance(d, ast.Name) and d.id == "on_purpose" for d in m.decorator_list)
                names, asserted = reach(name, set())
                out[f"{mod}.{cls.name}.{name}"] = (marked, bool(names & BREAK_CALLS), bool(names & PASS_CALLS) or asserted)
    return out


class Split(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.every = smoke_split.load(MODULES)
        cls.ids = [t.id() for t in cls.every]
        cls.guard = [t.id() for t in smoke_split.select(cls.every, "guard")]
        cls.breaks = [t.id() for t in smoke_split.select(cls.every, "breaks")]

    def test_guard_and_breaks_partition_both_modules(self):
        self.assertFalse([t for t in self.every if smoke_split.loader_failure(t)], "a module failed to load")
        self.assertEqual(len(self.ids), len(set(self.ids)))
        self.assertEqual(set(self.guard) & set(self.breaks), set())
        self.assertEqual(sorted(self.guard + self.breaks), sorted(self.ids))
        self.assertEqual(sorted(t.id() for t in smoke_split.select(self.every, "all")), sorted(self.ids))
        for mod in MODULES:                       # both modules contribute to both sets
            self.assertTrue(any(i.startswith(mod + ".") for i in self.guard), mod)
            self.assertTrue(any(i.startswith(mod + ".") for i in self.breaks), mod)

    def test_build_output_and_core_renders_stay_before_the_deploy(self):
        for name in NAMED_GUARDS:
            hits = [i for i in self.ids if i.endswith("." + name)]
            self.assertEqual(len(hits), 1, name)
            self.assertIn(hits[0], self.guard, name)

    def test_marked_exactly_when_the_test_only_breaks_the_page(self):
        st = structural()
        self.assertEqual(set(st), set(self.ids))        # the source reading sees every loaded test
        for tid, (marked, brk, ok) in sorted(st.items()):
            with self.subTest(tid):
                self.assertEqual(marked, brk and not ok,
                                 "mark @on_purpose a test that only breaks the page; never one that renders a passing page")
        self.assertEqual(sorted(i for i, v in st.items() if v[0]), sorted(self.breaks))   # the runner reads the mark

    def test_a_marked_test_reads_a_failing_smoke_run(self):
        # The mark's own sources: every marked test reaches run_smoke or run_timing (the deliberate break's result).
        for tid, (marked, brk, _) in structural().items():
            if marked:
                self.assertTrue(brk, tid)

    def test_select_rejects_an_unknown_set_and_keeps_loader_failures_everywhere(self):
        with self.assertRaises(ValueError):
            smoke_split.select(self.every, "quick")
        failed = smoke_split.load(["tests.no_such_smoke_module"])
        self.assertTrue(failed and all(smoke_split.loader_failure(t) for t in failed))
        for which in smoke_split.SETS:
            self.assertEqual(len(smoke_split.select(failed, which)), len(failed), which)


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ttw.workflow(BOARD)
        cls.jobs = cls.wf["jobs"]

    def _step(self, job, prefix):
        return ttw.step_named(self.wf, job, prefix)

    def test_the_build_job_runs_the_guard_set_before_the_upload(self):
        st = self.jobs["build"]["steps"]
        i, s = self._step("build", "Browser smoke test (gate)")
        self.assertEqual(" ".join(str(s["run"]).split()), GUARD_CMD)
        self.assertEqual(str(s["env"]["REQUIRE_BROWSER"]), "1")
        self.assertNotIn("continue-on-error", s)
        self.assertNotIn("if", s)
        i_build, _ = self._step("build", "Build data/board.json")
        i_up = next(k for k, x in enumerate(st) if str(x.get("uses", "")).startswith("actions/upload-pages-artifact"))
        i_inst, _ = self._step("build", "Install browser for smoke test")
        self.assertLess(i_build, i)               # test_live_board_if_built reads this build's board
        self.assertLess(i_inst, i)
        self.assertLess(i, i_up)                  # before anything can deploy
        # No other step runs the page modules (one way in: the runner's sets).
        for k, x in enumerate(st):
            if k != i:
                self.assertNotIn("test_page", str(x.get("run", "")), x.get("name"))

    def test_the_breaks_job_runs_on_every_pull_request_and_push(self):
        j = self.jobs["smoke-breaks"]
        self.assertEqual(j["if"], "github.event_name == 'pull_request' || github.event_name == 'push'")
        self.assertIn("pull_request", self.wf["on"])
        self.assertEqual(self.wf["on"]["push"]["branches"], ["main"])
        self.assertNotIn("needs", j)              # starts with the build, never waits on it
        self.assertNotIn("continue-on-error", j)
        self.assertGreaterEqual(int(j["timeout-minutes"]), 30)
        _, s = self._step("smoke-breaks", "Browser smoke test (deliberate breaks)")
        self.assertEqual(" ".join(str(s["run"]).split()), BREAKS_CMD)
        self.assertEqual(str(s["env"]["REQUIRE_BROWSER"]), "1")
        self.assertNotIn("continue-on-error", s)
        self.assertNotIn("if", s)
        # The same browser as the deploy gate, and the private assets the fixtures read.
        _, inst = self._step("smoke-breaks", "Install browser for smoke test")
        _, inst_b = self._step("build", "Install browser for smoke test")
        self.assertEqual(inst["run"], inst_b["run"])
        uses = [str(x.get("uses", "")) for x in j["steps"]]
        self.assertIn("actions/setup-node@v4", uses)
        self.assertIn("actions/setup-python@v5", uses)
        self._step("smoke-breaks", "Fetch private assets")

    def test_the_deploy_path_never_waits_for_the_breaks_job(self):
        # Owner first (30 Nov): the deploy needs the build only.
        for job in ("gate", "slot", "build", "deploy"):
            needs = self.jobs[job].get("needs", [])
            needs = [needs] if isinstance(needs, str) else needs
            self.assertNotIn("smoke-breaks", needs, job)

    def test_the_split_meta_test_is_in_the_deploy_gate(self):
        self.assertIn("tests.test_smoke_split", self.wf["env"]["OFFLINE_TESTS"].split())


# ------------------------------------------------------------------------------------------------- the runner
FAKE = '''
import os, sys, unittest
from smoke_split import on_purpose

SETUPS = []

class A(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("FAKE_SETUP") == "raise":
            raise RuntimeError("Node + Playwright are required")
        if os.environ.get("FAKE_SETUP") == "skip":
            raise unittest.SkipTest("no browser")
        SETUPS.append(os.getpid())
        if len(SETUPS) > 1:
            raise AssertionError("setUpClass ran twice in one worker")

    def test_one(self):
        pass

    def test_two(self):
        if os.environ.get("FAKE_FAIL") == "guard":
            self.fail("a guard failed")

    def test_three(self):
        for i in range(2):
            with self.subTest(i=i):
                if os.environ.get("FAKE_FAIL") == "sub" and i:
                    self.fail("a subtest failed")

    @on_purpose
    def test_break(self):
        if os.environ.get("FAKE_FAIL") == "break":
            raise ValueError("a break errored")
        if os.environ.get("FAKE_FAIL") == "die":
            os._exit(3)
'''


class Runner(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        Path(self.d.name, "fake_smoke_mod.py").write_text(FAKE)

    def tearDown(self):
        self.d.cleanup()

    def run_it(self, which, workers=2, **env):
        e = dict(os.environ)
        e.pop("FAKE_FAIL", None)
        e.pop("FAKE_SETUP", None)
        e.update(env)
        e["PYTHONPATH"] = os.pathsep.join([self.d.name, str(ROOT / "tests")] +
                                          ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else []))
        p = subprocess.run([sys.executable, str(ROOT / "tests" / "run_smoke.py"), "--set", which, "--workers",
                            str(workers), "fake_smoke_mod"], capture_output=True, text=True, env=e, timeout=120)
        return p.returncode, p.stdout + p.stderr

    def test_counts_and_selects(self):
        for which, n in (("guard", 3), ("breaks", 1), ("all", 4)):
            code, out = self.run_it(which)
            self.assertEqual(code, 0, out)
            self.assertIn(f"set {which}: {n} of 4 tests", out)
            self.assertRegex(out, rf"Ran {n} tests in [\d.]+s \(\d workers; selected {n}\)\nOK\n")
        code, out = self.run_it("guard", workers=0)           # 0: every core
        self.assertEqual(code, 0, out)

    def test_a_failure_anywhere_fails_its_set(self):
        code, out = self.run_it("guard", FAKE_FAIL="guard")
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL: test_two", out)
        self.assertIn("a guard failed", out)                  # the traceback is printed
        self.assertIn("FAILED (failures=1)", out)
        code, out = self.run_it("breaks", FAKE_FAIL="guard")  # not in the breaks set
        self.assertEqual(code, 0, out)
        code, out = self.run_it("breaks", FAKE_FAIL="break")
        self.assertEqual(code, 1, out)
        self.assertIn("FAILED (errors=1)", out)
        code, out = self.run_it("guard", FAKE_FAIL="sub")
        self.assertEqual(code, 1, out)
        self.assertIn("a subtest failed", out)

    def test_a_missing_browser_fails_every_test_it_would_run(self):
        code, out = self.run_it("guard", FAKE_SETUP="raise")
        self.assertEqual(code, 1, out)
        self.assertIn("FAILED (errors=3)", out)
        self.assertIn("Node + Playwright are required", out)
        code, out = self.run_it("guard", FAKE_SETUP="skip")   # without REQUIRE_BROWSER the class skips, as unittest
        self.assertEqual(code, 0, out)
        self.assertIn("OK (skipped=3)", out)

    def test_a_worker_that_dies_fails_the_run(self):
        code, out = self.run_it("all", FAKE_FAIL="die")
        self.assertEqual(code, 1, out)
        self.assertIn("never ran: fake_smoke_mod.A.test_break", out)
        self.assertIn("ran 3 of 4 selected tests", out)

    def test_nothing_selected_fails(self):
        Path(self.d.name, "fake_smoke_mod.py").write_text("import unittest\nclass A(unittest.TestCase):\n"
                                                          "    def test_one(self):\n        pass\n")
        code, out = self.run_it("breaks")
        self.assertEqual(code, 1, out)
        self.assertIn("no tests selected", out)

    def test_an_import_error_fails_both_sets(self):
        Path(self.d.name, "fake_smoke_mod.py").write_text("import no_such_module_anywhere\n")
        for which in ("guard", "breaks"):
            code, out = self.run_it(which)
            self.assertEqual(code, 1, (which, out))

    def test_longest_first_and_unknown_first(self):
        class T:
            def __init__(self, i):
                self.i = f"m.C.test_{i}"

            def id(self):
                return self.i
        tests = [T(i) for i in range(3)]
        ids = [t.id() for t in tests]
        times = {ids[0]: 1.0, ids[1]: 9.0}
        self.assertEqual([t.id() for t in run_smoke.ordered(tests, times)], [ids[2], ids[1], ids[0]])
        self.assertEqual(run_smoke.ordered(tests, {}), tests)
        self.assertEqual(run_smoke.known_times(Path(self.d.name, "missing.json")), {})


if __name__ == "__main__":
    unittest.main()
