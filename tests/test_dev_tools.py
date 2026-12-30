"""Offline tests for the shared check tools (scripts/dev/). Synthetic data only: no network, no
cache, no numpy."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent / "scripts" / "dev"


def load(name):
    """scripts/dev/<name>.py under the private name the tools use for each other."""
    if "dev_" + name not in sys.modules:
        spec = importlib.util.spec_from_file_location("dev_" + name, DEV / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["dev_" + name] = mod
        spec.loader.exec_module(mod)
    return sys.modules["dev_" + name]


G, B, M = load("gate"), load("boards"), load("mutate")

LONG = "Auto-sub: Brown (8.0), set by Sun 20:00. " + "Smith is 72% to play and worth 12.1 if he is active. " * 3


def board(team, why="Smith 72% to play, 12.1 if active.", extra=None):
    return {"generated_at": f"2026-12-0{team}T18:00:00Z", "team": {"roster_id": team}, "week": 13,
            "late_swap": [{"player_id": "7525", "text": "Auto-sub Brown for Smith by Sun 20:00. Smith 72% to play."}],
            "qb_changes": [{"team": "ARI", "why": "Beck Out (Sleeper), Slovis next on the depth chart"}],
            "suggestions": {"week": [{"text": "Auto-sub Brown for Smith", "why": why, "kind": "late_swap"}] + (extra or [])},
            "players": [{"player_id": "7525", "exp_pts": 12.1}]}


def write(d, boards):
    (Path(d) / "boards").mkdir(parents=True)
    for b in boards:
        (Path(d) / "boards" / f"{b['team']['roster_id']}.json").write_text(json.dumps(b))
    return d


class Boards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a = write(Path(self.tmp.name) / "a", [board(1), board(2)])
        self.lines = []

    def out(self, line):
        self.lines.append(line)

    def test_diff_names_sections_and_changed_texts(self):
        new = board(2, why="Smith 60% to play.", extra=[{"text": "Start Jones at FLEX", "why": "9.9 vs 9.1"}])
        new["players"][0]["exp_pts"] = 11.0
        b = write(Path(self.tmp.name) / "b", [board(1), new])
        self.assertEqual(B.diff(self.a, b, out=self.out), 1)
        self.assertIn("1 | identical", self.lines)
        self.assertIn("2 | suggestions 3, players 1", self.lines)
        self.assertIn("2 | suggestions.week[0].why | Smith 72% to play, 12.1 if active. | Smith 60% to play.", self.lines)
        self.assertIn("2 | suggestions.week[1].text | <absent> | Start Jones at FLEX", self.lines)
        self.assertFalse([ln for ln in self.lines if "exp_pts" in ln], "a number is not a changed text")
        self.assertEqual(self.lines[-1], "1 of 2 identical")

    def test_diff_identical_and_ignore(self):
        self.assertEqual(B.diff(self.a, self.a, out=self.out), 0)
        self.assertEqual(self.lines[-1], "2 of 2 identical")
        later = board(2)
        later["generated_at"] = "2026-12-09T00:00:00Z"
        b = write(Path(self.tmp.name) / "b", [board(1), later])
        self.assertEqual(B.diff(self.a, b, out=self.out), 1)
        self.assertEqual(B.diff(self.a, b, ignore=("generated_at",), out=self.out), 0)

    def test_diff_cuts_long_texts_and_reports_a_missing_board(self):
        b = write(Path(self.tmp.name) / "b", [board(1, why=LONG)])
        self.assertEqual(B.diff(self.a, b, out=self.out), 1)
        self.assertIn("2 | no board after", self.lines)
        row = next(ln for ln in self.lines if "suggestions.week[0].why" in ln)
        self.assertLessEqual(len(row.split(" | ")[-1]), 160)
        self.assertEqual(self.lines[-1], "0 of 2 identical")
        self.assertEqual(B.diff(Path(self.tmp.name) / "none", Path(self.tmp.name) / "none2", out=self.out), 2)

    def test_texts_lengths_sentences_and_cap(self):
        d = write(Path(self.tmp.name) / "t", [board(1), board(2, why=LONG)])
        self.assertEqual(B.texts(d, cap=140, out=self.out), (5, 1))
        over = [ln for ln in self.lines if ln.startswith("OVER")]
        self.assertEqual(len(over), 1)
        self.assertIn(f"2 | suggestions.week[0].why | why | {len(LONG)} | 4 |", over[0])
        card = "Auto-sub Brown for Smith by Sun 20:00. Smith 72% to play."
        self.assertIn(f"ok | all | late_swap[0].text | card | {len(card)} | 2 | {card}", self.lines)
        self.assertEqual(self.lines[-1], "5 texts on 2 boards, 1 over 140 characters")
        self.lines.clear()
        B.texts(d, cap=140, over_only=True, out=self.out)
        self.assertEqual(len(self.lines), 3)

    def test_sentences_ignore_decimals(self):
        self.assertEqual(B.sentences("Smith 72% to play, 12.1 if active."), 1)
        self.assertEqual(B.sentences("Set by Sun 20:00. Check news! Then start him"), 3)

    def test_snapshot_keeps_file_times_and_fixes_the_clock(self):
        src = Path(self.tmp.name) / "cache"
        (src / "boards").mkdir(parents=True)
        (src / "a.json").write_text("{}")
        (src / "boards" / "1.json").write_text("{}")
        stamp = B.parse_iso("2026-12-01T17:58:47Z")
        os.utime(src / "a.json", (stamp, stamp))
        os.utime(src / "boards" / "1.json", (stamp + 9000, stamp + 9000))     # nested files don't set the clock
        self.assertEqual(B.iso(B.snapshot_now(src)), "2026-12-01T18:00:00Z")
        dst = Path(self.tmp.name) / "snap"
        self.assertEqual(B.snapshot(src, dst, out=self.out), 0)
        self.assertEqual(json.loads((dst / "SNAPSHOT.json").read_text())["now"], "2026-12-01T18:00:00Z")
        self.assertEqual((dst / "a.json").stat().st_mtime, stamp)
        self.assertEqual(B.iso(B.snapshot_now(dst)), "2026-12-01T18:00:00Z")
        self.assertEqual(B.snapshot(src, dst, out=self.out), 2, "an existing snapshot is never overwritten")

    def test_build_refuses_a_folder_that_is_not_a_checkout(self):
        self.assertEqual(B.build(self.tmp.name, self.tmp.name, Path(self.tmp.name) / "out", out=self.out), 2)
        self.assertFalse((Path(self.tmp.name) / "out").exists())


YML = """
      - name: Offline tests
        run: python -m unittest tests.test_offline tests.test_matrix tests.test_status -v
      - name: Page
        run: python -m unittest tests.test_page -v
"""
REPORT = """..E.F
======================================================================
ERROR: test_slot (tests.test_sub.Slots.test_slot)
A docstring line
----------------------------------------------------------------------
Traceback (most recent call last):
  File "x.py", line 3, in test_slot
NameError: name '_last' is not defined

======================================================================
FAIL: test_cap (tests.test_cards.Cap.test_cap) (n=1)
----------------------------------------------------------------------
Traceback (most recent call last):
AssertionError: 150 not less than or equal to 140

----------------------------------------------------------------------
Ran 5 tests in 0.012s

FAILED (failures=1, errors=1)
"""


class Gate(unittest.TestCase):
    def test_list_is_the_offline_line_of_the_workflow(self):
        self.assertEqual(G.gate_list(YML), ["tests.test_offline", "tests.test_matrix", "tests.test_status"])
        self.assertEqual(G.gate_list("run: python -m unittest tests.test_page -v"), [])

    def test_report_gives_names_and_reasons_only(self):
        self.assertEqual(G.summary(REPORT), ("Ran 5 tests in 0.012s", "FAILED (failures=1, errors=1)"))
        self.assertEqual(G.failures(REPORT), [
            ("ERROR", "tests.test_sub.Slots.test_slot", "NameError: name '_last' is not defined"),
            ("FAIL", "tests.test_cards.Cap.test_cap", "AssertionError: 150 not less than or equal to 140")])
        self.assertEqual(G.failures("...\n" + "-" * 70 + "\nRan 3 tests in 0.1s\n\nOK\n"), [])

    def test_a_stale_pyc_is_never_read(self):
        """A same-length edit within the same second keeps the source's mtime and size, so Python's check
        passes an old __pycache__ .pyc and the tests ran the old code (BACKLOG §3, 7 Dec 2026). The gate
        compiles every module from its source."""
        import py_compile
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            tree = Path(d)
            (tree / "tests").mkdir()
            (tree / "tests" / "__init__.py").write_text("")
            src = tree / "lib.py"
            src.write_text("X = 1\n")
            st = src.stat()
            py_compile.compile(str(src), cfile=str(tree / "__pycache__" / f"lib.{sys.implementation.cache_tag}.pyc"),
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)   # not hash-checked, even with SOURCE_DATE_EPOCH set
            src.write_text("X = 2\n")
            os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns))
            (tree / "tests" / "test_lib.py").write_text(
                "import unittest\nimport lib\nclass T(unittest.TestCase):\n"
                "    def test_new_code(self):\n        self.assertEqual(lib.X, 2)\n")
            stale = subprocess.run([sys.executable, "-c", "import lib; print(lib.X)"], cwd=d, capture_output=True,
                                   text=True, env={**{k: v for k, v in os.environ.items() if k != "PYTHONPYCACHEPREFIX"},
                                                   "PYTHONDONTWRITEBYTECODE": "1"})   # as a plain run (the gate sets a prefix)
            self.assertEqual(stale.stdout.strip(), "1", "the setup must leave a .pyc that Python would read")
            rc, report = G.run_tests(tree, ["tests.test_lib"], no_numpy=True)
            self.assertEqual(rc, 0, report)


class Mutate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tree = Path(self.tmp.name) / "tree"
        (self.tree / "tests").mkdir(parents=True)
        (self.tree / "lib.py").write_text("def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
        (self.tree / "tests" / "test_lib.py").write_text(textwrap.dedent("""
            import socket, unittest
            import lib
            class T(unittest.TestCase):
                def test_add(self):
                    self.assertEqual(lib.add(2, 3), 5)
                def test_network_is_blocked(self):
                    with self.assertRaises(OSError):
                        socket.create_connection(("example.com", 80), timeout=1)
                    with socket.socket() as s, self.assertRaises(OSError):
                        s.connect(("192.0.2.1", 80))
                def test_numpy_is_hidden(self):
                    with self.assertRaises(ImportError):
                        import numpy
        """))

    def test_one_caught_one_missed_and_the_tree_is_left_alone(self):
        spec = M.load_spec(json.dumps([
            {"id": "A", "what": "add subtracts", "file": "lib.py", "old": "return a + b", "new": "return a - b",
             "tests": ["tests.test_lib"]},
            {"id": "B", "what": "sub adds (no test)", "file": "lib.py", "old": "return a - b", "new": "return a + b",
             "tests": "tests.test_lib"},
            {"id": "C", "what": "old text absent", "file": "lib.py", "old": "return a * b", "new": "return 0",
             "tests": ["tests.test_lib"]}]))
        before, lines = (self.tree / "lib.py").read_text(), []
        self.assertEqual(M.run(self.tree, spec, no_numpy=True, out=lines.append), (1, 3))
        self.assertEqual(lines, ["A: caught | add subtracts | tests.test_lib.T.test_add",
                                 "B: MISSED | sub adds (no test) | no test failed",
                                 "C: MISSED | old text absent | not applied: old text found 0 times in lib.py",
                                 "1 of 3 caught"])
        self.assertEqual((self.tree / "lib.py").read_text(), before)
        self.assertEqual(sorted(p.name for p in self.tree.iterdir()), ["lib.py", "tests"])

    def test_a_test_that_already_fails_is_not_a_catch(self):
        (self.tree / "tests" / "test_old.py").write_text(
            "import unittest\nclass Old(unittest.TestCase):\n    def test_broken(self):\n        self.fail('before any mutation')\n")
        spec = [{"id": "B", "what": "sub adds (no test)", "file": "lib.py", "old": "return a - b", "new": "return a + b",
                 "tests": ["tests.test_lib", "tests.test_old"]}]
        lines = []
        self.assertEqual(M.run(self.tree, spec, no_numpy=True, out=lines.append), (0, 1))
        self.assertEqual(lines, ["baseline: 1 already failing, not counted: tests.test_old.Old.test_broken",
                                 "B: MISSED | sub adds (no test) | no test failed", "0 of 1 caught"])

    def test_spec_forms(self):
        literal = "MUTATIONS = [\n  # a comment\n  ('N1', 'what', 'scripts/x.py', 'old', 'new', ['tests.test_x']),\n]"
        self.assertEqual(M.load_spec(literal), [{"id": "N1", "what": "what", "file": "scripts/x.py", "old": "old",
                                                 "new": "new", "tests": ["tests.test_x"]}])
        with self.assertRaises(ValueError):
            M.load_spec('[{"id": "N2", "file": "x.py"}]')


RS = load("rules_split_check")
DC = load("docs_check")

SPLIT_BASE = "# Title\n\n## League\n- keep rule one\n  - sub rule `keepers.x`\n\n## Page\n- page rule A\n- page rule B\n- tail rule\n"
PTR = "- **Page rules:** `.claude/rules/page.md`, loaded by path."
FM = '---\npaths:\n  - "scripts/*.py"\n  - "index.html"\n---\n'
TRACKED = ["index.html", "scripts/display.py", "scripts/dev/gate.py", "CLAUDE.md"]


def split_files(claude=None, page=None, extra=None):
    files = {"CLAUDE.md": claude if claude is not None else
             "# Title\n\n## League\n- keep rule one\n  - sub rule `keepers.x`\n\n## Page\n" + PTR + "\n- tail rule\n",
             ".claude/rules/page.md": page if page is not None else FM + "\n## Page\n- page rule A\n- page rule B\n"}
    files.update(extra or {})
    return files


class RulesSplit(unittest.TestCase):
    """scripts/dev/rules_split_check.py on synthetic text (no git): a move is word for word or it fails."""

    def bad(self, files, part):
        r = RS.check_split(SPLIT_BASE, files, expected_pointers=1)
        errs = r["errors"] + RS.check_paths(files, TRACKED)
        self.assertTrue(r["missing"] or errs, "the split should fail")
        self.assertTrue(any(e.startswith(part) for e in errs) or (part == "(a)" and r["missing"]), (r, errs))
        return r, errs

    def test_a_clean_split_passes(self):
        files = split_files()
        r = RS.check_split(SPLIT_BASE, files, expected_pointers=1)
        self.assertEqual((r["missing"], r["errors"]), ([], []))
        self.assertEqual([l for f, l in r["exceptions"] if f == "CLAUDE.md"], [PTR])
        self.assertEqual(RS.check_paths(files, TRACKED), [])
        self.assertEqual(RS.check_size(files["CLAUDE.md"]), [])

    def test_a_dropped_line_fails(self):
        r, _ = self.bad(split_files(page=FM + "## Page\n- page rule A\n"), "(a)")
        self.assertEqual(r["missing"], ["- page rule B"])

    def test_one_character_changed_fails(self):
        r, errs = self.bad(split_files(page=FM + "## Page\n- page rule A\n- page rule C\n"), "(d)")
        self.assertEqual(r["missing"], ["- page rule B"])

    def test_indentation_changed_fails(self):
        claude = "# Title\n## League\n- keep rule one\n    - sub rule `keepers.x`\n## Page\n" + PTR + "\n- tail rule\n"
        r, _ = self.bad(split_files(claude=claude), "(d)")
        self.assertEqual(r["missing"], ["  - sub rule `keepers.x`"])

    def test_a_line_in_two_rules_files_fails(self):
        other = '---\npaths:\n  - "index.html"\n---\n- page rule B\n'
        self.bad(split_files(extra={".claude/rules/other.md": other}), "(b)")

    def test_a_repeated_section_heading_is_allowed(self):
        other = '---\npaths:\n  - "index.html"\n---\n## Page\n- page rule B\n'
        page = FM + "## Page\n- page rule A\n"
        r = RS.check_split(SPLIT_BASE, split_files(page=page, extra={".claude/rules/other.md": other}), expected_pointers=1)
        self.assertEqual((r["missing"], r["errors"]), ([], []))

    def test_two_lines_swapped_fail(self):
        self.bad(split_files(page=FM + "## Page\n- page rule B\n- page rule A\n"), "(c)")

    def test_an_extra_line_that_is_no_pointer_fails(self):
        claude = split_files()["CLAUDE.md"] + "- a new rule nobody asked for\n"
        self.bad(split_files(claude=claude), "(d)")
        claude = split_files()["CLAUDE.md"] + "- **Other:** `.claude/rules/x.md`\n"
        self.bad(split_files(claude=claude), "(d)")   # a pointer too many: the count is fixed

    def test_a_rules_file_without_paths_fails(self):
        self.bad(split_files(page="## Page\n- page rule A\n- page rule B\n"), "(e)")
        self.bad(split_files(page="---\ndescription: x\n---\n## Page\n- page rule A\n- page rule B\n"), "(e)")

    def test_a_glob_matching_no_file_fails(self):
        page = '---\npaths:\n  - "scripts/nothing_*.py"\n---\n## Page\n- page rule A\n- page rule B\n'
        _, errs = self.bad(split_files(page=page), "(e)")
        self.assertIn("scripts/nothing_*.py", errs[0])

    def test_globs(self):
        self.assertTrue(RS.glob_re("scripts/**/*.py").match("scripts/dev/gate.py"))
        self.assertTrue(RS.glob_re("scripts/**/*.py").match("scripts/x.py"))
        self.assertFalse(RS.glob_re("scripts/*.py").match("scripts/dev/gate.py"))
        self.assertTrue(RS.glob_re("tests/test_?ub.py").match("tests/test_sub.py"))

    def test_size_limit(self):
        self.assertEqual(len(RS.check_size("x\n" * 200)), 1)
        self.assertEqual(RS.check_size("x\n" * 199), [])

    def test_docs_check_reads_rules_files_from_the_root(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(DC.targets(Path(d))[0], "CLAUDE.md")
            self.assertNotIn(".claude/rules/page.md", DC.targets(Path(d)))
            (Path(d) / ".claude" / "rules").mkdir(parents=True)
            (Path(d) / ".claude" / "rules" / "page.md").write_text("x\n")
            (Path(d) / ".claude" / "rules" / "auto-subs.md").write_text("x\n")
            t = DC.targets(Path(d))
            self.assertEqual(t[:3], ["CLAUDE.md", ".claude/rules/auto-subs.md", ".claude/rules/page.md"])
            self.assertIn("reports/rules_detail.md", t)


ARCH_CLAUDE = "# Title\n- keep rule `keep.x`\n- old rule `gone.y` at 3%\n"
ARCH_RULES = '---\npaths:\n  - "scripts/x.py"\n---\n- rules line `r.z` at 4 days\n- second rules line\n'


def archive_case(new_claude="# Title\n- keep rule `keep.x`\n", new_rules=ARCH_RULES, archive=None):
    """New and old files (path -> text) for docs_check.check: the old CLAUDE.md and rules file above."""
    new = {"CLAUDE.md": new_claude, ".claude/rules/page.md": new_rules, "reports/rules_detail.md": "# Detail\n",
           "BACKLOG.md": "# Backlog\n", "reports/backlog_archive.md": "# Archive\n"}
    new.update({f"reports/archive/{k}": v for k, v in (archive or {}).items()})
    old = {"CLAUDE.md": ARCH_CLAUDE, "BACKLOG.md": "# Backlog\n", ".claude/rules/page.md": ARCH_RULES}
    return new, old


def total(new, old):
    rows, missing = DC.check(new, old)
    return sum(len(v) for v in missing.values()), missing


class DocsArchive(unittest.TestCase):
    """docs_check reads the per-branch archive files (reports/archive/*.md; owner, 27 Dec 2026: "Build both
    (Recommended)") as well as rules_detail.md, for the line and the token check, CLAUDE.md and rules files."""

    def test_a_claude_line_found_only_in_an_archive_file_passes(self):
        new, old = archive_case(archive={"2026-12-27-x.md": "## From CLAUDE.md\n- old rule `gone.y` at 3%\n"})
        self.assertEqual(total(new, old)[0], 0)

    def test_a_claude_line_removed_and_found_nowhere_is_missing(self):
        n, missing = total(*archive_case())
        self.assertEqual(missing["line: CLAUDE.md"], ["- old rule `gone.y` at 3%"])
        self.assertIn("`gone.y`", missing["token: CLAUDE.md"])
        self.assertGreater(n, 0)

    def test_a_rules_line_found_only_in_an_archive_file_passes(self):
        cut = '---\npaths:\n  - "scripts/x.py"\n---\n- second rules line\n'
        new, old = archive_case(new_rules=cut, archive={
            "2026-12-27-x.md": "## From CLAUDE.md\n- old rule `gone.y` at 3%\n",
            "2026-12-28-claude-y.md": "## From .claude/rules/page.md\n- rules line `r.z` at 4 days\n"})
        self.assertEqual(total(new, old)[0], 0)

    def test_a_rules_line_removed_and_found_nowhere_is_missing(self):
        cut = '---\npaths:\n  - "scripts/x.py"\n---\n- second rules line\n'
        new, old = archive_case(new_rules=cut, archive={"2026-12-27-x.md": "- old rule `gone.y` at 3%\n"})
        n, missing = total(new, old)
        self.assertEqual(missing["line: .claude/rules/*.md"], ["- rules line `r.z` at 4 days"])
        self.assertEqual(missing["token: .claude/rules/*.md"], ["4 days", "`r.z`"])
        self.assertEqual(n, 3)

    def test_a_token_found_only_in_an_archive_file_passes(self):
        # the line is reworded in CLAUDE.md (so the line itself sits in the archive); its token only there too
        new, old = archive_case(new_claude="# Title\n- keep rule `keep.x`\n- new rule at 3%\n",
                                archive={"2026-12-27-x.md": "- old rule `gone.y` at 3%\n"})
        self.assertEqual(total(new, old)[0], 0)
        new["reports/archive/2026-12-27-x.md"] = "- old rule at 3%\n- old rule `gone.y` at 3%x\n"
        n, missing = total(new, old)
        self.assertEqual(missing["token: CLAUDE.md"], [])     # `gone.y` is found in the archive file
        self.assertEqual(missing["line: CLAUDE.md"], ["- old rule `gone.y` at 3%"])

    def test_archive_files_are_found_at_run_time_and_none_is_fine(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for p, t in archive_case()[0].items():
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                (root / p).write_text(t)
            self.assertEqual(DC.archive_files(root), [])
            self.assertEqual(set(DC.new_files(root)), set(archive_case()[0]))
            self.assertEqual(total(DC.new_files(root), archive_case()[1])[1]["line: CLAUDE.md"],
                             ["- old rule `gone.y` at 3%"])
            (root / "reports" / "archive").mkdir()
            (root / "reports" / "archive" / "README.md").write_text("What this folder is.\n")
            self.assertEqual(DC.archive_files(root), [])
            (root / "reports" / "archive" / "2026-12-28-b.md").write_text("- old rule `gone.y` at 3%\n")
            (root / "reports" / "archive" / "2026-12-27-a.md").write_text("x\n")
            self.assertEqual(DC.archive_files(root), ["reports/archive/2026-12-27-a.md",
                                                      "reports/archive/2026-12-28-b.md"])
            self.assertIn("reports/archive/2026-12-28-b.md", DC.targets(root))
            self.assertEqual(total(DC.new_files(root), archive_case()[1])[0], 0)

    def test_old_rules_files_are_read_at_the_base_ref(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            git = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=True)
            git("init", "-q")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "t")
            (root / "CLAUDE.md").write_text(ARCH_CLAUDE)
            (root / "BACKLOG.md").write_text("# Backlog\n")
            git("add", ".")
            git("commit", "-qm", "no rules folder")
            self.assertEqual(set(DC.old_files("HEAD", root)), {"CLAUDE.md", "BACKLOG.md"})
            (root / ".claude" / "rules").mkdir(parents=True)
            (root / ".claude" / "rules" / "page.md").write_text(ARCH_RULES)
            (root / ".claude" / "rules" / "notes.txt").write_text("x\n")
            git("add", ".")
            git("commit", "-qm", "rules")
            old = DC.old_files("HEAD", root)
            self.assertEqual(sorted(old), [".claude/rules/page.md", "BACKLOG.md", "CLAUDE.md"])
            self.assertEqual(old[".claude/rules/page.md"], ARCH_RULES)


class PrReady(unittest.TestCase):
    """scripts/dev/pr_ready.py (reports/harness_review.md R5; owner, 27 Dec 2026: "Harness: Build both
    (Recommended)"): the gate in both modes, the docs check and git merge-tree, three lines, exit 1 on any
    failure. subprocess.run is mocked: no real gate run here."""
    GATE_OK = "gate: 300 modules in /x, network blocked\nRan 4465 tests in 250.1s ... OK (skipped=103)\n"
    GATE_BAD = ("gate: 300 modules in /x, network blocked, numpy hidden\nRan 4465 tests in 249.0s ... FAILED "
                "(failures=1)\nFAIL tests.test_x.T.test_y | AssertionError\n")
    DOCS_OK = "base abc\ncheck items missing\nmissing lines and tokens: 0\n"
    DOCS_BAD = "base abc\nMISSING CLAUDE.md lines: - a rule\nmissing lines and tokens: 2\n"
    MERGE_BAD = "5968c177\nCLAUDE.md\nreports/rules_detail.md\n\nAuto-merging CLAUDE.md\nCONFLICT (content): ...\n"

    def setUp(self):
        self.P = load("pr_ready")

    def fake(self, gate=(0, GATE_OK), nonp=None, docs=(0, DOCS_OK), merge=(0, "5968c177\n")):
        """A subprocess.run stand-in answering each tool by its command line; an exception instance is raised."""
        nonp = nonp if nonp is not None else (0, self.GATE_OK.replace("blocked", "blocked, numpy hidden"))
        self.calls = []

        def run(cmd, **kw):
            self.calls.append(list(cmd))
            line = " ".join(map(str, cmd))
            pick = (merge if "merge-tree" in line else docs if "docs_check.py" in line
                    else nonp if "--no-numpy" in line else gate)
            if isinstance(pick, BaseException):
                raise pick
            return subprocess.CompletedProcess(cmd, pick[0], stdout=pick[1], stderr="")
        return run

    def go(self, argv=(), **answers):
        import contextlib
        import io
        from unittest import mock
        buf = io.StringIO()
        with mock.patch.object(self.P.subprocess, "run", side_effect=self.fake(**answers)), \
                contextlib.redirect_stdout(buf):
            rc = self.P.main(list(argv))
        return rc, buf.getvalue().splitlines()

    ALL_PASS = ["gate: PASS | numpy: Ran 4465 tests in 250.1s OK (skipped=103) | no numpy: Ran 4465 tests in "
                "250.1s OK (skipped=103)",
                "docs: PASS | missing lines and tokens: 0",
                "merge: PASS | no conflicts with origin/main"]

    def test_all_pass_three_pass_lines_exit_0(self):
        rc, lines = self.go()
        self.assertEqual(rc, 0)
        self.assertEqual(lines, self.ALL_PASS)
        self.assertEqual(len(self.calls), 4)
        joined = [" ".join(c) for c in self.calls]
        self.assertTrue(joined[0].endswith("gate.py") and joined[1].endswith("gate.py --no-numpy"), joined)
        self.assertIn("docs_check.py --base origin/main", joined[2])
        self.assertEqual(self.calls[3], ["git", "merge-tree", "--write-tree", "--name-only", "HEAD", "origin/main"])

    def test_numpy_gate_failure(self):
        rc, lines = self.go(gate=(1, self.GATE_BAD.replace(", numpy hidden", "")))
        self.assertEqual(rc, 1)
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("gate: FAIL (numpy) | numpy: Ran 4465 tests in 249.0s FAILED"), lines[0])
        self.assertTrue(lines[0].endswith("| no numpy: Ran 4465 tests in 250.1s OK (skipped=103)"), lines[0])
        self.assertEqual(lines[1:], self.ALL_PASS[1:])

    def test_no_numpy_gate_failure(self):
        rc, lines = self.go(nonp=(1, self.GATE_BAD))
        self.assertEqual(rc, 1)
        self.assertTrue(lines[0].startswith("gate: FAIL (no numpy) | numpy: Ran 4465 tests in 250.1s OK"), lines[0])
        self.assertIn("| no numpy: Ran 4465 tests in 249.0s FAILED (failures=1)", lines[0])
        self.assertEqual(lines[1:], self.ALL_PASS[1:])

    def test_docs_failure(self):
        rc, lines = self.go(docs=(1, self.DOCS_BAD))
        self.assertEqual(rc, 1)
        self.assertEqual(lines, [self.ALL_PASS[0], "docs: FAIL | missing lines and tokens: 2", self.ALL_PASS[2]])

    def test_merge_conflict_names_the_files(self):
        rc, lines = self.go(merge=(1, self.MERGE_BAD))
        self.assertEqual(rc, 1)
        self.assertEqual(lines[:2], self.ALL_PASS[:2])
        self.assertEqual(lines[2], "merge: FAIL | conflicts with origin/main: CLAUDE.md, reports/rules_detail.md")

    def test_a_gate_run_without_a_ran_line_fails(self):
        rc, lines = self.go(nonp=(1, "gate: 300 modules\n  ImportError: no module named x\n"))
        self.assertEqual(rc, 1)
        self.assertTrue(lines[0].startswith("gate: FAIL (no numpy)"), lines[0])
        self.assertIn("no numpy: no 'Ran' line (exit 1", lines[0])
        rc, lines = self.go(gate=(0, "gate: 300 modules\n"))       # even with exit 0
        self.assertEqual(rc, 1)
        self.assertTrue(lines[0].startswith("gate: FAIL (numpy)"), lines[0])

    def test_failed_with_a_zero_exit_fails(self):
        rc, lines = self.go(gate=(0, self.GATE_BAD.replace(", numpy hidden", "")))
        self.assertEqual(rc, 1)
        self.assertTrue(lines[0].startswith("gate: FAIL (numpy)"), lines[0])

    def test_ok_with_a_nonzero_exit_fails(self):
        rc, lines = self.go(gate=(2, self.GATE_OK))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (numpy)", lines[0])
        self.assertIn("(exit 2)", lines[0])

    def test_a_tool_that_cannot_start_or_times_out_fails_without_a_crash(self):
        rc, lines = self.go(docs=FileNotFoundError(2, "No such file", "python3"))
        self.assertEqual(rc, 1)
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[1].startswith("docs: FAIL | could not start"), lines[1])
        rc, lines = self.go(nonp=subprocess.TimeoutExpired(["gate.py"], 2400))
        self.assertEqual(rc, 1)
        self.assertEqual(lines[0].split(" | ")[0], "gate: FAIL (no numpy)")
        self.assertIn("no numpy: timed out after 2400s", lines[0])
        rc, lines = self.go(merge=OSError("git missing"))
        self.assertEqual(rc, 1)
        self.assertTrue(lines[2].startswith("merge: FAIL"), lines[2])
        self.assertEqual(lines[:2], self.ALL_PASS[:2])

    def test_only_and_base_are_passed_through(self):
        rc, lines = self.go(["--only", "tests.test_dev_tools", "tests.test_protocol", "--base", "origin/x"])
        self.assertEqual(rc, 0)
        for c in self.calls[:2]:
            self.assertEqual(c[c.index("--only") + 1:][:2], ["tests.test_dev_tools", "tests.test_protocol"])
        self.assertEqual(self.calls[2][-2:], ["--base", "origin/x"])
        self.assertEqual(self.calls[3][-1], "origin/x")
        self.assertEqual(lines[2], "merge: PASS | no conflicts with origin/x")

    def test_exactly_three_stdout_lines_in_every_case(self):
        for kw in ({}, {"gate": (1, "")}, {"docs": (1, "")}, {"merge": (128, "fatal: bad ref\n")}):
            rc, lines = self.go(**kw)
            self.assertEqual(len(lines), 3, (kw, lines))
            self.assertEqual([l.split(":")[0] for l in lines], ["gate", "docs", "merge"])
            self.assertEqual(rc, 0 if not kw else 1)


class BuildLag(unittest.TestCase):
    """scripts/dev/build_lag.py (build status round 2, part G): made-up runs and jobs, no network."""
    WF = textwrap.dedent('''
        on:
          schedule:
            - cron: "10 4 * * *"
            - cron: "10 16 * * 3"
            - cron: "8,23 17 * * 0"
        jobs:
          gate:
            if: (github.event_name == 'schedule' && !startsWith(github.event.schedule, '10 '))
        ''')

    @staticmethod
    def run_jobs(rid, start, gate, deploy_done, build="success", deploy="success"):
        run = {"id": rid, "status": "completed", "run_started_at": start}
        return run, [{"name": "gate", "conclusion": gate}, {"name": "build", "conclusion": build},
                     {"name": "deploy", "conclusion": deploy, "completed_at": deploy_done}]

    def sample(self, n_on=2):
        L = load("build_lag")
        pairs = [self.run_jobs(1, "2026-12-16T04:20:00Z", "skipped", "2026-12-16T05:05:00Z"),   # d 10, D 45, lag 55
                 self.run_jobs(2, "2026-12-16T16:15:00Z", "skipped", "2026-12-16T17:00:00Z"),   # Wed 16:10: others
                 self.run_jobs(3, "2026-12-17T09:10:00Z", "skipped", "2026-12-17T09:50:00Z"),   # d 300: late
                 self.run_jobs(4, "2026-12-20T17:09:00Z", "success", "2026-12-20T18:00:00Z"),   # gated, built
                 self.run_jobs(5, "2026-12-20T17:24:00Z", "success", None, "skipped", "skipped"),
                 self.run_jobs(6, "2026-12-18T04:11:00Z", "skipped", "2026-12-18T04:40:00Z", deploy="failure")]
        for i in range(n_on - 2):
            pairs.append(self.run_jobs(10 + i, f"2026-12-{19 + i % 9:02d}T04:12:00Z", "skipped",
                                       f"2026-12-{19 + i % 9:02d}T04:50:00Z"))
        runs = [r for r, _ in pairs]
        jobs = {r["id"]: j for r, j in pairs}
        return L, L.analyse(runs, jobs, self.WF)

    def test_rows(self):
        L, rows = self.sample()
        by = {r["id"]: r for r in rows}
        self.assertEqual(sorted(by), [1, 2, 3, 4])                       # deploy skipped or failed: left out
        self.assertEqual((by[1]["d"], by[1]["D"], by[1]["lag"], by[1]["on_time"], by[1]["others"]),
                         (10, 45, 55, True, True))         # 04:10 daily rebuilds other teams too
        self.assertEqual((by[2]["cron"], by[2]["others"], by[2]["lag"]), ("10 16 * * 3", True, 50))
        self.assertEqual((by[3]["firing"], by[3]["d"], by[3]["on_time"]), ("2026-12-17T04:10:00Z", 300, False))
        self.assertEqual((by[4]["kind"], by[4]["D"]), ("gated", 51))

    def test_rule_and_guards(self):
        L, rows = self.sample()
        s = L.summarise(rows)
        self.assertFalse(s["apply"])                                     # 2 on-time runs < 10: the page keeps 1 h
        self.assertIn("stays 1", s["guard"])
        self.assertEqual((s["late"]["n"], s["late"]["d"], s["gated_D"]["n"]), (1, [300], 1))
        L, rows = self.sample(n_on=12)
        s = L.summarise(rows)
        self.assertTrue(s["apply"])
        self.assertEqual(s["value_h"], 1.0)                              # largest on-time lag 55 min -> 1.0 h
        self.assertEqual(s["orange_at_value"], 0)
        self.assertEqual(s["build_status_r2_keep_1h"], 0)
        self.assertEqual(s["on_time"]["lag"]["n"], 12)
        self.assertEqual([L.up(m) for m in (1, 15, 16, 60, 61, 181)], [0.25, 0.25, 0.5, 1.0, 1.25, 3.25])
        rows.append(dict(rows[0], id=99, d=59, lag=59 + 200))            # an on-time run past 3 h: reported only
        s = L.summarise(rows)
        self.assertEqual(s["value_h"], 4.5)
        self.assertFalse(s["apply"])
        self.assertIn("PM", s["guard"])

    def test_cache_is_read_without_gh(self):
        L = load("build_lag")
        with tempfile.TemporaryDirectory() as d:
            path = "repos/x/runs?a=1"
            f = Path(d) / (path.replace("/", "_").replace("?", "_").replace("&", "_").replace("=", "_") + ".json")
            f.write_text(json.dumps({"ok": 1}))
            self.assertEqual(L.gh(path, Path(d)), {"ok": 1})


class OneSourceAudit(unittest.TestCase):
    """scripts/dev/onesource/audit.mjs: the harvest the one-source audit compares (before / after). It needs a
    browser, so here only what a re-run relies on: it is documented, takes the site and the output path, freezes
    the clock at the board's build time and reads the views whose totals must agree."""

    def setUp(self):
        self.src = (DEV / "onesource" / "audit.mjs").read_text()

    def test_documented_with_its_arguments(self):
        readme = (DEV / "README.md").read_text()
        self.assertIn("onesource/audit.mjs SITE OUT.json", readme)
        self.assertIn("const [root, out, only] = process.argv.slice(2);", self.src)

    def test_clock_is_frozen_at_the_boards_build_time(self):
        self.assertIn("Date.parse(board.generated_at)", self.src)
        self.assertIn("static now() { return t; }", self.src)

    def test_reads_every_view_that_prints_a_team_total(self):
        for sel in ("#matchup h2.score", "#matchup .hbar .num", "#grp-start", ".wv-lede .sc", ".fw-tab", "#sheet"):
            self.assertIn(sel, self.src, sel)
        self.assertIn('Array.from({ length: 12 }', self.src)      # all 12 boards by default


class DeployLag(unittest.TestCase):
    """scripts/dev/parity/deploy_lag.py on round 1's saved runs (board parity round 2, conditions 1 and 2)."""

    def test_on_the_saved_round_1_runs(self):
        import importlib.util
        import io
        import tarfile
        from contextlib import redirect_stdout
        path = DEV / "parity" / "deploy_lag.py"
        spec = importlib.util.spec_from_file_location("dev_deploy_lag", path)
        DL = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(DL)
        base = DL.baseline()
        self.assertGreater(base["main"]["n"], 50)
        self.assertGreater(base["pull_request"]["n"], 50)
        self.assertGreater(base["main"]["hold_p90"], base["main"]["upload_p90"])
        with tarfile.open(DL.BASELINE) as tf, tempfile.TemporaryDirectory() as d:
            # the first saved run whose owner deploy succeeded (a main run)
            jobs = next(j for j in (json.load(tf.extractfile(m)) for m in tf.getmembers()
                                    if "/jobs/" in m.name and m.name.endswith(".json"))
                        if any(x["name"] == "deploy" and x["conclusion"] == "success" for x in j["jobs"]))
            (Path(d) / "j.json").write_text(json.dumps(jobs))
            r = DL.report(jobs, base=base)
            self.assertEqual(r["hold_change_s"], 0)          # round 1: no others job
            self.assertIsNone(r["B_min"])
            # A same-workflow others job of 6 minutes after the deploy holds the group 6 minutes longer.
            dep = next(j for j in jobs["jobs"] if j["name"] == "deploy")
            t = DL.ts(dep["completed_at"])
            extra = {"name": "deploy-others", "status": "completed", "conclusion": "success",
                     "started_at": dep["completed_at"],
                     "completed_at": (t + __import__("datetime").timedelta(minutes=6)).strftime("%Y-%m-%dT%H:%M:%SZ")}
            r2 = DL.report({"jobs": jobs["jobs"] + [extra]}, base=base)
            self.assertEqual(r2["B_min"], 6.0)
            self.assertFalse(r2["hold_ok"])
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(DL.main([str(Path(d) / "j.json")]), 0)
        self.assertIn("owner's deploy", buf.getvalue())
        self.assertIn("checks:", buf.getvalue())


if __name__ == "__main__":
    unittest.main()


class ParityAuditStrict(unittest.TestCase):
    """Board parity test 17: scripts/dev/parity/audit.py --strict exits 0 only when no path differs by ownership
    (a difference the owner's board has against every other board), no teams.json row is skipped or queued, the
    owner's board carries no other team's wrap and only the season guard's lines are the owner's alone."""

    @staticmethod
    def board(rid: int, **extra) -> dict:
        b = {"team": {"name": f"Team {rid}", "roster_id": rid}, "week": 17, "generated_at": "2026-12-29T18:00:00Z",
             "build_due_utc": "2026-12-30T04:10:00Z", "players": [{"id": str(rid), "name": f"P{rid}", "v": 10.0}],
             "matchup": {"win_prob": 0.5, "win_prob_before": 0.5}, "warnings": ["shared line"],
             "wrap": {"prev": {"week": 16}}}
        b.update(extra)
        return b

    def run_audit(self, owner: dict, others: dict, rows: dict | None = None, strict: bool = True) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "data"
            (root / "boards").mkdir(parents=True)
            (root / "board.json").write_text(json.dumps(owner))
            (root / "boards" / "1.json").write_text(json.dumps(owner))
            teams = [{"roster_id": 1, "team": "Team 1", "board": True, "stale": False}]
            for rid, b in others.items():
                (root / "boards" / f"{rid}.json").write_text(json.dumps(b))
                teams.append({"roster_id": rid, "team": f"Team {rid}", "board": True, "stale": False, **(rows or {}).get(rid, {})})
            (root / "teams.json").write_text(json.dumps({"owner_roster_id": 1, "teams": teams}))
            cmd = [sys.executable, "-I", str(DEV / "parity" / "audit.py"), str(root), "--out", str(Path(d) / "out")]
            out = subprocess.run(cmd + (["--strict"] if strict else []), capture_output=True, text=True, timeout=60)
            return out.returncode, out.stdout + out.stderr

    def others(self, **extra) -> dict:
        return {rid: self.board(rid, **extra) for rid in (2, 3, 4)}

    def test_parity_audit_strict(self):
        same = self.others()
        rc, out = self.run_audit(self.board(1), same)
        self.assertEqual(rc, 0, out)
        self.assertIn("strict: PASS", out)
        # a section on the owner's board alone, and one on every board but his: ownership paths
        for owner, others, what in ((self.board(1, owner_note="x"), same, "owner_note"),
                                    (self.board(1), self.others(teams_note="x"), "teams_note"),
                                    (self.board(1, matchup={"win_prob": 0.5}), same, "matchup.win_prob_before")):
            with self.subTest(what):
                rc, out = self.run_audit(owner, others)
                self.assertEqual(rc, 1, out)
                self.assertIn(what, out)
                self.assertEqual(self.run_audit(owner, others, strict=False)[0], 0)   # without --strict it reports only
        # a key one other board has (its roster state) is not about ownership
        some = self.others()
        some[3]["late_swap"] = [{"text": "Swap"}]
        self.assertEqual(self.run_audit(self.board(1), some)[0], 0)
        # a skipped or queued teams.json row, the owner's wrap carrying every team's part, a warning only he has
        for rows, owner, what in (({2: {"stale": True, "reason": "skipped: owner-only build"}}, self.board(1), "skipped"),
                                  ({3: {"stale": True, "reason": "queued: built after the owner's board"}}, self.board(1), "queued"),
                                  (None, self.board(1, wrap={"prev": {"week": 16, "by_roster": {"2": {}}}}), "by_roster"),
                                  (None, self.board(1, warnings=["shared line", "Odds: no sims"]), "Odds: no sims")):
            with self.subTest(what):
                rc, out = self.run_audit(owner, same, rows)
                self.assertEqual(rc, 1, out)
                self.assertIn(what, out)
        # the parity set's owner-only line (the season guard's) is allowed; a failed team is a fault, not ownership
        guard = self.board(1, warnings=["shared line", "WR blend has missed by more this season: see the Wrap."])
        self.assertEqual(self.run_audit(guard, same)[0], 0)
        self.assertEqual(self.run_audit(self.board(1), same, {4: {"stale": True, "reason": "failed: KeyError"}})[0], 0)
