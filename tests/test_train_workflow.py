"""The blend's CI wiring and weekly training job (offline, standard library).

- Both workflow files parse (a small YAML-subset reader below: CI has no PyYAML; with PyYAML installed the files
  are also checked against it).
- Every module in OFFLINE_TESTS exists; the new suites are on it.
- board.yml: the fast-build pickle has its own cache entry, saved by full builds only and restored by fast builds
  only; the data cache never carries it; every blend step is gated on the switch.
- train_blend.yml: Tuesday schedule, timeout, pinned libraries, commits only on success and only from main, to the
  training branch; never calls train_blend.py without --root.
- scripts/dev/train_weekly.py: graded week, walk-forward gaps, the LAST_WEEK pin, --root on every train_blend
  call, refresh failures, the data branch's stores and the newer-export overlay.
"""
import csv
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import train_weekly as TW  # noqa: E402

BOARD = ROOT / ".github" / "workflows" / "board.yml"
# The training job's one push: blend-train to the PRIVATE repo with the LEDGER_TOKEN secret (reports/private_assets.md).
PRIVATE_BT_PUSH = ('git -c http.https://github.com/.extraheader= push -q '
                   '"https://x-access-token:${LEDGER_TOKEN}@github.com/${LEDGER_REPO}.git" blend-train:blend-train 2>/dev/null \\')
TRAIN = ROOT / ".github" / "workflows" / "train_blend.yml"


# ---------------------------------------------------------------------------------------------- YAML subset
class YamlError(ValueError):
    pass


def _strip_comment(line: str) -> str:
    q = None
    for i, c in enumerate(line):
        if q:
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
    return line.rstrip()


def _scalar(v: str, n=None):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return v[1:-1]
    if v[:1] in "'\"":
        raise YamlError(f"line {n}: unclosed quote: {v[:60]}")
    if not v.startswith(("[", "{")) and re.search(r":(\s|$)", v):
        raise YamlError(f"line {n}: a colon and space inside a plain scalar (quote it): {v[:60]}")
    if v.startswith("[") and v.endswith("]"):
        return [_scalar(x) for x in v[1:-1].split(",") if x.strip()]
    if v.startswith("{") and v.endswith("}"):
        out = {}
        for part in v[1:-1].split(","):
            if part.strip():
                k, _, x = part.partition(":")
                out[k.strip()] = _scalar(x)
        return out
    return v


_KEY = re.compile(r"^([A-Za-z0-9_.\-/]+|\"[^\"]+\"|'[^']+'):(?:\s+(.*))?$")


def load_yaml(text: str):
    """The block-style YAML subset GitHub workflows use: mappings, sequences, plain/quoted/flow scalars, `|` and `>`
    block scalars. Raises YamlError on a tab, an odd indent or a line that fits nowhere."""
    raw = text.splitlines()
    for n, line in enumerate(raw, 1):
        if "\t" in line[: len(line) - len(line.lstrip())]:
            raise YamlError(f"line {n}: tab in indentation")
        rest = line
        while "${{" in rest:                    # every expression closes on its line (GitHub fails it at run time)
            rest = rest[rest.index("${{") + 3:]
            if "}}" not in rest or ("${{" in rest and rest.index("${{") < rest.index("}}")):
                raise YamlError(f"line {n}: unclosed ${{{{ expression")
            rest = rest[rest.index("}}") + 2:]
    lines = []      # (indent, text, line number, raw); block-scalar lines are kept raw and marked
    i = 0
    while i < len(raw):
        s = _strip_comment(raw[i])
        if not s.strip():
            i += 1
            continue
        ind = len(s) - len(s.lstrip())
        lines.append((ind, s.strip(), i + 1))
        m = re.search(r":\s*([|>][-+]?)$", s)
        if m:
            block, j = [], i + 1
            while j < len(raw) and (not raw[j].strip() or len(raw[j]) - len(raw[j].lstrip()) > ind):
                block.append(raw[j])
                j += 1
            while block and not block[-1].strip():
                block.pop()
            cut = min((len(b) - len(b.lstrip()) for b in block if b.strip()), default=0)
            body = [b[cut:] for b in block]
            lines.append((None, ("\n" if m.group(1)[0] == "|" else " ").join(body), i + 2))
            i = j
            continue
        i += 1
    node, k = _parse(lines, 0, lines[0][0] if lines else 0)
    if k != len(lines):
        raise YamlError(f"line {lines[k][2]}: unexpected indentation")
    return node


def _parse(lines, k, ind):
    if k >= len(lines):
        return None, k
    if lines[k][1].startswith("- ") or lines[k][1] == "-":
        return _seq(lines, k, ind)
    return _map(lines, k, ind)


def _value(lines, k, ind, rest):
    """The value after `key:` on line k-1 (already consumed): inline, a block scalar, or a nested node."""
    if rest is not None and rest[:1] in ("|", ">"):
        return lines[k][1], k + 1
    if rest:
        return _scalar(rest, lines[k - 1][2]), k
    if k < len(lines) and lines[k][0] is not None and (
            lines[k][0] > ind or (lines[k][0] == ind and lines[k][1].startswith("- "))):
        return _parse(lines, k, lines[k][0])
    return None, k


def _map(lines, k, ind):
    out = {}
    while k < len(lines) and lines[k][0] == ind and not lines[k][1].startswith("- "):
        m = _KEY.match(lines[k][1])
        if not m:
            raise YamlError(f"line {lines[k][2]}: not a key: {lines[k][1][:60]}")
        key = _scalar(m.group(1))
        if key in out:
            raise YamlError(f"line {lines[k][2]}: duplicate key {key}")
        out[key], k = _value(lines, k + 1, ind, m.group(2))
    if k < len(lines) and lines[k][0] is not None and lines[k][0] > ind:
        raise YamlError(f"line {lines[k][2]}: unexpected indentation")
    return out, k


def _seq(lines, k, ind):
    out = []
    while k < len(lines) and lines[k][0] == ind and (lines[k][1].startswith("- ") or lines[k][1] == "-"):
        body = lines[k][1][2:].strip() if lines[k][1] != "-" else ""
        if not body:
            v, k = _parse(lines, k + 1, lines[k + 1][0]) if k + 1 < len(lines) else (None, k + 1)
            out.append(v)
            continue
        if _KEY.match(body):
            # a mapping that starts on the dash line: re-read it as a mapping at the dash's indent + 2
            lines = lines[:k] + [(ind + 2, body, lines[k][2])] + lines[k + 1:]
            v, k = _map(lines, k, ind + 2)
            out.append(v)
            continue
        out.append(_scalar(body, lines[k][2]))
        k += 1
    return out, k


def workflow(path: Path) -> dict:
    return load_yaml(path.read_text())


def steps(wf: dict, job: str) -> list[dict]:
    return wf["jobs"][job]["steps"]


def step_named(wf: dict, job: str, prefix: str) -> tuple[int, dict]:
    for i, s in enumerate(steps(wf, job)):
        if str(s.get("name", "")).startswith(prefix):
            return i, s
    raise AssertionError(f"{job}: no step named {prefix!r}")


# ---------------------------------------------------------------------------------------------- the reader
class YamlSubset(unittest.TestCase):
    def test_colons_and_expressions_that_are_fine(self):
        doc = load_yaml("a: b:c\nb: 'x: y'\nc: \"${{ a }}: ${{ b }}\"\nd: https://x.y/z\ne: ${{ a && 'b' }}\n"
                        "f: {k: v}\n")
        self.assertEqual(doc["a"], "b:c")
        self.assertEqual(doc["b"], "x: y")
        self.assertEqual(doc["d"], "https://x.y/z")
        self.assertEqual(doc["f"], {"k": "v"})

    def test_reads_the_shapes_workflows_use(self):
        doc = load_yaml("a: 1\nb:\n  - x\n  - name: y\n    run: |\n      echo 1\n      # kept\n    if: c == 'd'  # note\n"
                        "c: [p, q]\nd: >-\n  one\n  two\ne: 'q # not a comment'\n")
        self.assertEqual(doc["a"], "1")
        self.assertEqual(doc["b"][0], "x")
        self.assertEqual(doc["b"][1]["run"], "echo 1\n# kept")
        self.assertEqual(doc["b"][1]["if"], "c == 'd'")
        self.assertEqual(doc["c"], ["p", "q"])
        self.assertEqual(doc["d"], "one two")
        self.assertEqual(doc["e"], "q # not a comment")

    def test_refuses_broken_indentation_tabs_and_duplicates(self):
        for bad in ("a:\n  b: 1\n   c: 2\n", "a:\n\tb: 1\n", "a: 1\na: 2\n", "a:\n  - x\n    y: 1\n  z\n",
                    "name: Blend: switch\n", "- name: a: b\n", "if: ${{ inputs.x\n", "a: ${{ x }} and ${{ y\n",
                    "a:\n  run: |\n    echo ${{ github.sha\n", "a: 'open\n", "- 'x\n"):
            with self.assertRaises(YamlError, msg=bad):
                load_yaml(bad)


class WorkflowsParse(unittest.TestCase):
    def test_both_workflows_parse(self):
        for p in (BOARD, TRAIN):
            wf = workflow(p)
            self.assertIn("on", wf, p.name)
            self.assertTrue(wf["jobs"], p.name)
            for name, job in wf["jobs"].items():
                for s in job.get("steps", []):
                    self.assertTrue("uses" in s or "run" in s, f"{p.name} {name}: {s}")

    def test_pyyaml_agrees_where_installed(self):
        try:
            import yaml
        except ImportError:
            if os.environ.get("REQUIRE_PYYAML"):         # the numpy job installs it: a skip there is a failure
                raise
            self.skipTest("PyYAML not installed (the subset reader above is the CI check)")
        for p in (BOARD, TRAIN):
            ref = yaml.safe_load(p.read_text())
            mine = workflow(p)
            self.assertEqual(sorted(ref[True if True in ref else "on"]), sorted(mine["on"]), p.name)
            self.assertEqual(sorted(ref["jobs"]), sorted(mine["jobs"]), p.name)
            for j in ref["jobs"]:
                self.assertEqual([s.get("name") for s in ref["jobs"][j].get("steps", [])],
                                 [s.get("name") for s in mine["jobs"][j].get("steps", [])], f"{p.name} {j}")
                self.assertEqual([str(s.get("if")) for s in ref["jobs"][j].get("steps", []) if "if" in s],
                                 [str(s.get("if")) for s in mine["jobs"][j].get("steps", []) if "if" in s])


# ---------------------------------------------------------------------------------------------- board.yml
class Board(unittest.TestCase):
    def setUp(self):
        self.wf = workflow(BOARD)

    def test_every_offline_module_exists_and_the_blend_suites_run(self):
        mods = self.wf["env"]["OFFLINE_TESTS"].split() + self.wf["env"]["TRAIN_TESTS"].split()
        self.assertEqual(len(mods), len(set(mods)))
        for m in mods:
            self.assertTrue((ROOT / (m.replace(".", "/") + ".py")).exists(), m)
        for m in ("tests.test_blend_model", "tests.test_blend_live", "tests.test_features_store",
                  "tests.test_fs_live", "tests.test_fs_champ", "tests.test_train_workflow"):
            self.assertIn(m, mods)

    def test_the_build_job_saves_no_cache_through_the_combined_action(self):
        for s in steps(self.wf, "build"):
            self.assertFalse(str(s.get("uses", "")).startswith("actions/cache@"), s.get("name"))

    def test_pickle_saved_by_full_builds_only_and_never_in_the_data_cache(self):
        i_move, move = step_named(self.wf, "build", "Keep the blend's fast-build state out")
        i_pkl, pkl = step_named(self.wf, "build", "Save the blend's fast-build state")
        i_data, data = step_named(self.wf, "build", "Save data cache")
        self.assertLess(i_move, i_pkl)
        self.assertLess(i_move, i_data)
        self.assertEqual(pkl["uses"], "actions/cache/save@v4")
        self.assertIn("env.FAST_BUILD != '1'", pkl["if"])
        self.assertEqual(pkl["with"]["path"], ".blend_facts")
        self.assertIn("mv .cache/blend_facts_*.pkl .blend_facts/", move["run"])
        self.assertNotIn("if", move)                  # always moved out, fast builds included
        self.assertEqual(data["with"]["path"], ".cache")
        self.assertEqual(data["with"]["key"], "data-${{ github.run_id }}")
        # the main cache restores before the build, as before; the live tests still find this run's entry
        i_restore, restore = step_named(self.wf, "build", "Restore data cache")
        self.assertEqual(restore["uses"], "actions/cache/restore@v4")
        self.assertEqual(restore["with"]["restore-keys"], "data-")
        i_build, _ = step_named(self.wf, "build", "Build data/board.json")
        self.assertLess(i_restore, i_build)
        self.assertLess(i_build, i_move)

    def test_pickle_restored_by_fast_builds_with_the_blend_on_only(self):
        i_r, r = step_named(self.wf, "build", "Restore the blend's fast-build state")
        i_p, p = step_named(self.wf, "build", "Put the fast-build state")
        i_build, _ = step_named(self.wf, "build", "Build data/board.json")
        self.assertEqual(r["uses"], "actions/cache/restore@v4")
        for s in (r, p):
            self.assertIn("env.FAST_BUILD == '1'", s["if"])
            self.assertIn("steps.blend.outputs.on == 'true'", s["if"])
        self.assertEqual(r["with"]["restore-keys"], "blend-facts-")
        self.assertLess(i_p, i_build)

    def test_every_blend_step_waits_for_the_switch(self):
        i_sw, sw = step_named(self.wf, "build", "Blend switch")
        self.assertEqual(sw["id"], "blend")
        self.assertIn("blend_live.load_switch()", sw["run"])
        for s in steps(self.wf, "build"):
            name = str(s.get("name", ""))
            if ("blend" in name.lower() or "fast-build" in name) and name not in (
                    "Blend switch", "Keep the blend's fast-build state out of the data cache",
                    "Save the blend's fast-build state (full builds only)",
                    "Keep the blend's source files out of the data cache"):
                self.assertIn("steps.blend.outputs.on == 'true'", s.get("if", ""), name)
        _, ov = step_named(self.wf, "build", "Blend exports from the training branch")
        self.assertEqual(ov.get("continue-on-error"), "true")
        self.assertIn("train_weekly.py overlay", ov["run"])

    def _shell(self, step, cwd, out=None):
        env = dict(os.environ, GITHUB_OUTPUT=str(out or Path(cwd, "gh_out")))
        p = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=cwd, env=env, capture_output=True, text=True,
                           timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return Path(env["GITHUB_OUTPUT"]).read_text() if Path(env["GITHUB_OUTPUT"]).exists() else ""

    def test_blend_source_files_have_their_own_daily_entry(self):
        """S3: the blend's source files leave the data cache; a full build with the blend on saves them once a day
        and restores them; nothing the board's own builds read moves (pregame lines, blend_live copies, the
        board's play-by-play, the wrap, next week's values)."""
        i_day, day = step_named(self.wf, "build", "Today (UTC)")
        i_r, r = step_named(self.wf, "build", "Restore the blend's source files")
        i_put, put = step_named(self.wf, "build", "Put the blend's source files")
        i_build, _ = step_named(self.wf, "build", "Build data/board.json")
        i_restore, _ = step_named(self.wf, "build", "Restore data cache")
        i_mv, mv = step_named(self.wf, "build", "Keep the blend's source files out")
        i_sv, sv = step_named(self.wf, "build", "Save the blend's source files")
        i_data, data = step_named(self.wf, "build", "Save data cache")
        self.assertLess(i_restore, i_r)                 # on top of the data cache
        self.assertTrue(i_day < i_r < i_put < i_build < i_mv < i_sv < i_data)
        for s in (day, r, put):
            self.assertEqual(s["if"], "env.FAST_BUILD != '1' && steps.blend.outputs.on == 'true'")
        self.assertEqual(r["id"], "blendsrc")
        self.assertEqual(r["with"], {"path": ".blend_src", "key": "blend-src-${{ steps.day.outputs.day }}",
                                     "restore-keys": "blend-src-"})
        self.assertEqual(sv["if"], "env.FAST_BUILD != '1' && steps.blend.outputs.on == 'true' && "
                                   "steps.blendsrc.outputs.cache-hit != 'true' && steps.src.outputs.n != '0'")
        self.assertEqual(sv["with"], {"path": ".blend_src", "key": "blend-src-${{ steps.day.outputs.day }}"})
        self.assertNotIn("if", mv)
        with tempfile.TemporaryDirectory() as d:
            c = Path(d, ".cache")
            (c / "pbp_raw").mkdir(parents=True)
            (c / "pbp_raw" / "play_by_play_2023.csv.gz").write_text("h")
            (c / "fs_scheme").mkdir()
            moved = ["pbp_participation_2024.csv", "pbp_participation_2024.csv.meta.json", "ftn_charting_2025.csv",
                     "ngs_passing.csv.gz", "qbr_week_level.csv", "qbr_week_level.csv.meta.json", "all_playcallers.csv"]
            kept = ["sleeper_proj_pregame_2026_13.json", "blend_live_2026_13.json", "play_by_play_2026.csv.gz",
                    "wrap_2026_12.json", "next_values_2026_14.json", "matrix_rows_2026_12.json", "games.csv",
                    "depth_charts_2026.csv", "players_nfl.json"]
            for n in moved + kept:
                (c / n).write_text(n)
            out = self._shell(mv, d)
            self.assertIn("n=", out)
            self.assertEqual(sorted(p.name for p in c.iterdir()), sorted(kept))
            self.assertEqual(sorted(p.name for p in Path(d, ".blend_src").iterdir()),
                             sorted(moved + ["pbp_raw", "fs_scheme"]))
            self.assertNotIn("n=0", out)
            self._shell(put, d)                          # the next full build: back in place
            self.assertTrue((c / "pbp_raw" / "play_by_play_2023.csv.gz").exists())
            self.assertFalse(Path(d, ".blend_src").exists())
            out = self._shell(mv, d, Path(d, "o2"))
            c2 = Path(d, "clean", ".cache")
            c2.mkdir(parents=True)
            (c2 / "board.json").write_text("{}")
            out = self._shell(mv, c2.parent, Path(d, "o3"))
            self.assertIn("n=0", out)                    # blend off: nothing moves, nothing to save
            self.assertEqual([p.name for p in c2.iterdir()], ["board.json"])

    def test_data_cache_saved_on_success_only_and_unchanged(self):
        """The data cache: same key and path as before, saved only by a successful run (default success()), fast
        builds included (their pregame projection lines and blend_live copies are what later builds read)."""
        _, data = step_named(self.wf, "build", "Save data cache")
        self.assertNotIn("if", data)
        self.assertEqual(data["uses"], "actions/cache/save@v4")
        self.assertEqual(data["with"], {"path": ".cache", "key": "data-${{ github.run_id }}"})
        _, restore = step_named(self.wf, "build", "Restore data cache")
        self.assertEqual(restore["with"], {"path": ".cache", "key": "data-${{ github.run_id }}", "restore-keys": "data-"})
        for s in steps(self.wf, "build"):
            if "cache/save" in str(s.get("uses", "")):
                self.assertNotIn("always()", str(s.get("if", "")), s.get("name"))
                self.assertNotIn("failure()", str(s.get("if", "")), s.get("name"))
                self.assertNotIn("continue-on-error", s, s.get("name"))

    def test_board_permissions_unchanged(self):
        self.assertEqual(self.wf["permissions"], {"contents": "read", "pages": "write", "id-token": "write"})
        # contents: read since the ledger moved to its private repo (29 Dec 2026): nothing pushes to this repo.
        self.assertEqual(self.wf["jobs"]["build"]["permissions"],
                         {"contents": "read", "pages": "write", "id-token": "write"})
        # The one push (the ledger's) goes through scripts/ledger_push.py since the second build records too
        # (30 Dec 2026): no git push line in board.yml; the helper's default remote is the private repo with the
        # token (tests/test_ledger_push.py).
        pushes = re.findall(r"git\b[^\n]*\bpush\b[^\n]*", BOARD.read_text())
        self.assertEqual(pushes, [])
        self.assertIn("python3 scripts/ledger_push.py --dir ../ledger", BOARD.read_text())
        self.assertIn('f"https://x-access-token:{token}@github.com/{os.environ.get(\'LEDGER_REPO\') or DEFAULT_REPO}.git"',
                      (ROOT / "scripts" / "ledger_push.py").read_text())

    def test_the_switch_step_reads_the_switch_as_the_build_does(self):
        """Only JSON true is on (blend_live.load_switch); a string "true" or 1 would run the blend steps for nothing."""
        import blend_live as BL
        _, sw = step_named(self.wf, "build", "Blend switch")
        code = re.search(r"<<'EOF'\n(.*?)\nEOF", sw["run"], re.S).group(1)
        with tempfile.TemporaryDirectory() as d:
            for doc, want in (({"positions": {"RB": True}}, "true"), ({"positions": {"RB": "true", "WR": 1}}, "false"),
                              ({"positions": {"QB": True}}, "false"), ("not json", "false"), (None, "false")):
                tree = Path(d, "t")
                if tree.exists():
                    import shutil
                    shutil.rmtree(tree)
                (tree / "scripts").mkdir(parents=True)
                (tree / "data").mkdir()
                (tree / "scripts" / "blend_live.py").write_text((ROOT / "scripts" / "blend_live.py").read_text())
                if doc is not None:
                    (tree / "data" / "blend_switch.json").write_text(doc if isinstance(doc, str) else json.dumps(doc))
                p = subprocess.run([sys.executable, "-"], input=code, text=True, cwd=tree, capture_output=True,
                                   timeout=60)
                self.assertEqual(p.stdout.strip(), f"on={want}", (doc, p.stderr[-500:]))
                if doc is not None:
                    self.assertEqual(any(BL.load_switch(tree / "data" / "blend_switch.json").values()), want == "true")

    def test_numpy_job_installs_the_training_libraries(self):
        run = " ".join(str(s.get("run", "")) for s in steps(self.wf, "numpy-tests"))
        self.assertIn("-r requirements-train.txt", run)
        self.assertRegex(run, r"pip install [^\n]*\bpyyaml==[\d.]+")           # the agreement test runs there
        _, t = step_named(self.wf, "numpy-tests", "Offline tests with numpy")
        self.assertEqual(t["env"]["REQUIRE_PYYAML"], "1")


# ---------------------------------------------------------------------------------------------- train_blend.yml
class Train(unittest.TestCase):
    def setUp(self):
        self.wf = workflow(TRAIN)
        self.job = self.wf["jobs"]["train"]
        self.text = TRAIN.read_text()

    def test_schedule_tuesday_and_manual_inputs(self):
        crons = [c["cron"] for c in self.wf["on"]["schedule"]]
        self.assertEqual([c.split()[4] for c in crons], ["2", "3"])     # Tuesday, and Wednesday's catch-up
        self.assertEqual(len({c.rsplit(" ", 1)[0] for c in crons}), 1)   # same time and months
        minute, hour, dom, month, dow = crons[0].split()
        self.assertEqual(dow, "2")
        self.assertEqual(month, "9-12")                 # the last fit (as of Week 17) is in December
        self.assertTrue(10 <= int(hour) <= 15, hour)   # after nflverse's overnight release, before 16:10's build
        self.assertNotEqual(minute, "0")
        # + slot (on-time runs, owner 29 Dec 2026; tests.test_on_time_builds holds what it does)
        self.assertEqual(set(self.wf["on"]["workflow_dispatch"]["inputs"]), {"season", "week", "force", "slot"})

    def test_timeout_python_threads_and_pinned_libraries(self):
        self.assertTrue(30 <= int(self.job["timeout-minutes"]) <= 180)
        self.assertEqual(self.wf["concurrency"]["group"], "train-blend")
        _, py = step_named(self.wf, "train", "Set up Python")
        self.assertEqual(py["with"]["python-version"], "3.13")
        _, inst = step_named(self.wf, "train", "Install the training libraries")
        self.assertIn("pip install --quiet -r requirements-train.txt", inst["run"])
        self.assertEqual(self.job["env"]["OMP_NUM_THREADS"], "1")
        req = [ln for ln in (ROOT / "requirements-train.txt").read_text().splitlines() if ln and not ln.startswith("#")]
        self.assertTrue(all(re.fullmatch(r"[a-z\-]+==[\d.]+", ln) for ln in req), req)
        self.assertTrue({"numpy", "scipy", "scikit-learn", "lightgbm"} <= {ln.split("==")[0] for ln in req})

    def test_every_train_blend_call_passes_root(self):
        calls = re.findall(r"train_blend\.py[^\n]*", self.text)
        for c in calls:
            self.assertIn("--root .cache/blend/mat", c)
        src = (ROOT / "scripts" / "dev" / "train_weekly.py").read_text()
        self.assertNotIn("guards", src)               # review N1: guards without --root reads stale matrices
        calls = re.findall(r"T\.(?:extend|current|fit|Inputs|guards)\([^\n]*", src)
        self.assertGreaterEqual(len(calls), 3)
        for c in calls:
            self.assertIn("MAT", c)

    def test_commits_only_after_a_successful_run_on_main_to_the_training_branch(self):
        i_run, run = step_named(self.wf, "train", "Train")
        i_c, c = step_named(self.wf, "train", "Commit the exports")
        self.assertLess(i_run, i_c)
        self.assertIn("success()", c["if"])
        self.assertIn("github.ref == 'refs/heads/main'", c["if"])
        # blend-train lives in the private repo (owner, 29 Dec 2026; reports/private_assets.md): pushed there with
        # LEDGER_TOKEN, never to this public repo's origin
        push = PRIVATE_BT_PUSH
        self.assertIn(push, c["run"])
        # any push, however written (git -C dir push, HEAD:main, --force, a refspec): exactly one, to blend-train
        pushes = re.findall(r"git\b[^\n]*\bpush\b[^\n]*", self.text)
        self.assertEqual(pushes, [push])
        self.assertNotIn("origin", self.text.replace("refs/heads/main", ""))
        # the main check, on the commit and on the assets push (scripts/assets.py push), and no other ref
        self.assertEqual(re.findall(r"refs/heads/\S*", self.text), ["refs/heads/main'"] * 2, "a ref other than the check")
        self.assertNotIn("HEAD:", self.text)
        self.assertNotRegex(self.text, r"git\b[^\n]*\b(?:update-ref|send-pack)\b")
        self.assertIn("train_weekly.py run", run["run"])
        self.assertNotIn("${{ inputs", run["run"])     # inputs reach the shell through env, never inline
        # exactly the write it needs, nothing wider (no actions, pages, id-token, packages ...), and no job widens it
        self.assertEqual(self.wf["permissions"], {"contents": "read"})    # nothing is pushed to this public repo
        self.assertNotIn("permissions", self.job)
        # the ref check exactly as written: success on main and a preflight that found work (no `|| true`, no always)
        self.assertEqual(c["if"], "success() && github.ref == 'refs/heads/main' && steps.pre.outputs.todo == 'true'")
        _, save = step_named(self.wf, "train", "Save the training cache")
        self.assertEqual(save["if"], "success() && steps.pre.outputs.todo == 'true'")
        self.assertNotIn("|| true", c["run"])
        self.assertNotIn("continue-on-error", c)

    def test_stores_come_from_the_branch_and_overlay_runs_before_training(self):
        i_rs, _ = step_named(self.wf, "train", "Stores from the training branch")
        i_run, _ = step_named(self.wf, "train", "Train")
        self.assertLess(i_rs, i_run)
        i_bc, bc = step_named(self.wf, "train", "Restore the board's data cache")
        i_tc, tc = step_named(self.wf, "train", "Restore the training cache")
        self.assertLess(i_tc, i_bc)                    # the board's fresher files land on top
        self.assertLess(i_bc, i_rs)                    # the branch's stores land last
        for s in (bc, tc):
            self.assertEqual(s["uses"], "actions/cache/restore@v4")
        _, save = step_named(self.wf, "train", "Save the training cache")
        self.assertIn("success()", save["if"])
        self.assertTrue(save["with"]["key"].startswith("train-"))
        self.assertEqual(save["with"]["path"], tc["with"]["path"])      # same paths, or the entry never restores
        self.assertIn(".cache/fstore", tc["with"]["path"].split())
        self.assertNotIn(".cache", tc["with"]["path"].split())          # never the whole folder: the board's is restored
        self.assertEqual(bc["with"]["path"], ".cache")


    def test_preflight_runs_first_and_gates_every_heavy_step(self):
        names = [str(s.get("name", s.get("uses", ""))) for s in self.job["steps"]]
        i_br, br = step_named(self.wf, "train", "Check out the training branch")
        i_pre, pre = step_named(self.wf, "train", "Preflight")
        self.assertEqual(pre["id"], "pre")
        self.assertLess(i_br, i_pre)
        # no branch: fail at once, naming the seeding step; never an empty orphan branch
        self.assertIn("exit 1", br["run"])
        self.assertIn("seed", br["run"])
        self.assertNotIn("--orphan", self.text)
        # the preflight is standard library: the runner's own python3, before Python is set up or anything restored
        self.assertIn("python3 scripts/dev/train_weekly.py preflight ../blend-train", pre["run"])
        self.assertNotIn("if", pre)
        self.assertNotIn("${{ inputs", pre["run"])
        for i, s in enumerate(self.job["steps"]):
            if i <= i_pre:
                self.assertNotIn("actions/setup-python", str(s.get("uses", "")), names[i])
                self.assertNotIn("actions/cache", str(s.get("uses", "")), names[i])
                continue
            if names[i].startswith("Upload the run report"):
                self.assertEqual(s["if"], "always()")
                continue
            self.assertIn("steps.pre.outputs.todo == 'true'", str(s.get("if", "")), names[i])
        _, run = step_named(self.wf, "train", "Train")
        self.assertEqual(run["env"]["SEASON"], "${{ steps.pre.outputs.season }}")
        self.assertEqual(run["env"]["WEEK"], "${{ steps.pre.outputs.week }}")


    def test_training_ranks_read_the_ledger_read_only(self):
        i_l, led = step_named(self.wf, "train", "Expert-rank scrapes from the prediction ledger")
        i_run, run = step_named(self.wf, "train", "Train")
        self.assertLess(i_l, i_run)
        self.assertEqual(run["env"]["LEDGER_DIR"], "../ledger")
        self.assertIn("fetch -q --depth 1 \"https://x-access-token:${LEDGER_TOKEN}@github.com/${LEDGER_REPO}.git\" ledger",
                      led["run"])
        self.assertEqual(led["env"]["LEDGER_TOKEN"], "${{ secrets.LEDGER_TOKEN }}")
        self.assertIn('[ -n "$LEDGER_TOKEN" ] || { echo "::error::LEDGER_TOKEN secret missing', led["run"])
        self.assertIn("git archive FETCH_HEAD", led["run"])
        self.assertIn("exit 1", led["run"])                 # no ledger: fail, never train unranked weeks
        self.assertNotIn("worktree", led["run"])
        self.assertNotRegex(self.text, r"git\b[^\n]*\bpush[^\n]*\bledger")

class PrivateLedger(unittest.TestCase):
    """The prediction ledger lives in a private repo (owner, 29 Dec 2026: "Move the ledger private"): the workflows
    read and push it only through LEDGER_REPO with the LEDGER_TOKEN secret, never this public repo's branch, and a
    missing secret records nothing, says so on the page and keeps the build green."""

    REPO = "louis-swanepoel1/nfl_fantasy_ledger"

    @staticmethod
    def _code(text: str) -> str:
        return "\n".join(_strip_comment(l) for l in text.splitlines())

    def test_never_the_public_ledger_branch(self):
        for path in (BOARD, TRAIN):
            code = self._code(path.read_text())
            self.assertNotRegex(code, r"\borigin\b[^\n]*\bledger\b", path.name)
            self.assertNotIn("origin/ledger", code, path.name)
            self.assertNotIn("github.repository", code.replace("github.repository_owner", ""), path.name)
            # Plain git lines; board.yml's lgit helper carries the URL in its definition, checked below and run in
            # test_with_secret_reads_the_private_repo_only.
            for line in re.findall(r"(?<![\w-])git(?:\s+-c\s+\S+)*\s+(?:fetch|push|ls-remote)\b[^\n]*", code):
                if "ledger" in line:
                    self.assertIn("${LEDGER_REPO}", line, line)
                    self.assertIn("${LEDGER_TOKEN}", line, line)
            self.assertEqual(workflow(path)["env"]["LEDGER_REPO"], self.REPO, path.name)
        helper = re.search(r"lgit\(\) \{[^\n]*", self._code(BOARD.read_text())).group(0)
        self.assertIn('"https://x-access-token:${LEDGER_TOKEN}@github.com/${LEDGER_REPO}.git" ledger', helper)

    def test_secret_wired_where_the_ledger_is_touched(self):
        wf = workflow(BOARD)
        for name in ("Check out the prediction ledger", "Record predictions in the ledger"):
            _, s = step_named(wf, "build", name)
            self.assertEqual(s["env"]["LEDGER_TOKEN"], "${{ secrets.LEDGER_TOKEN }}", name)
            self.assertTrue(s.get("continue-on-error"), name)
        gate = [s for s in steps(wf, "gate") if s.get("id") == "gate"][0]
        self.assertEqual(gate["env"]["LEDGER_TOKEN"], "${{ secrets.LEDGER_TOKEN }}")

    def _run(self, name: str, token: str):
        """Run a board.yml ledger step's script in a scratch repo with a logging fake git; (exit, git calls, env)."""
        _, step = step_named(workflow(BOARD), "build", name)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "repo").mkdir()
            (d / "bin").mkdir()
            log, genv = d / "git.log", d / "github_env"
            fake = d / "bin" / "git"
            fake.write_text(f'#!/bin/sh\necho "$@" >> "{log}"\n'
                            'case "$*" in *ls-remote*) echo "cdc7d849 refs/heads/ledger";; esac\nexit 0\n')
            fake.chmod(0o755)
            env = {"PATH": f"{d / 'bin'}:{os.environ.get('PATH', '/usr/bin:/bin')}", "GITHUB_ENV": str(genv),
                   "LEDGER_REPO": self.REPO, "LEDGER_TOKEN": token, "HOME": str(d)}
            r = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=d / "repo", env=env,
                               capture_output=True, text=True, timeout=60)
            calls = log.read_text().splitlines() if log.exists() else []
            return r.returncode, calls, (genv.read_text() if genv.exists() else ""), (d / "ledger").exists(), r.stdout

    def test_missing_secret_checks_nothing_out_and_warns(self):
        code, calls, genv, ledger_dir, out = self._run("Check out the prediction ledger", "")
        self.assertEqual(code, 0)
        self.assertFalse(ledger_dir)
        self.assertFalse([c for c in calls if re.search(r"\b(fetch|ls-remote|push|worktree)\b", c)], calls)
        self.assertFalse([c for c in calls if "origin" in c or "https://" in c], calls)
        self.assertIn("LEDGER_UNRECORDED=LEDGER_TOKEN secret missing", genv)
        self.assertIn("::warning::", out)

    def test_missing_secret_records_nothing(self):
        code, calls, _, _, out = self._run("Record predictions in the ledger", "")
        self.assertEqual(code, 0)
        self.assertEqual(calls, [])
        self.assertIn("::warning::prediction ledger not recorded", out)

    def test_with_secret_reads_the_private_repo_only(self):
        code, calls, genv, _, _ = self._run("Check out the prediction ledger", "tok")
        self.assertEqual(code, 0)
        remote = [c for c in calls if re.search(r"\b(fetch|ls-remote|push)\b", c)]
        self.assertTrue(remote)
        for c in remote:
            self.assertIn(f"https://x-access-token:tok@github.com/{self.REPO}.git", c)
            self.assertIn("http.https://github.com/.extraheader=", c)   # checkout's own credential cleared
        self.assertNotIn("LEDGER_UNRECORDED", genv)

    def test_page_warning(self):
        import ledger as LG
        self.assertIsNone(LG.unrecorded_warning({}))
        self.assertEqual(LG.unrecorded_warning({LG.UNRECORDED_ENV: "LEDGER_TOKEN secret missing"}),
                         "Prediction ledger not recorded this build (LEDGER_TOKEN secret missing)")
        self.assertIn("ledger.unrecorded_warning()", (ROOT / "scripts" / "build_board.py").read_text())
        self.assertEqual(LG.LEDGER_REPO, self.REPO)
        with mock.patch.dict(os.environ, {"LEDGER_REF": "x/y", "LEDGER_REPO": "a/b"}):
            self.assertEqual(LG.ledger_ref(), "x/y")
            self.assertEqual(LG.fetch_command(), "git fetch https://github.com/a/b ledger:refs/remotes/ledger/ledger")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(LG.ledger_ref(), "ledger/ledger")

    def test_gate_never_reads_this_repo_for_the_ledger(self):
        import ci_gate
        seen = []
        with mock.patch.object(ci_gate, "_get", lambda url, accept="", token=None: seen.append((url, token)) or b"[]"):
            with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "louis-swanepoel1/nfl_fantasy", "GITHUB_TOKEN": "g",
                                              "LEDGER_REPO": self.REPO}, clear=True):
                with self.assertRaises(RuntimeError):
                    ci_gate._ledger_read("")
                self.assertEqual(seen, [])
                os.environ["LEDGER_TOKEN"] = "t"
                ci_gate._ledger_read("")
        self.assertEqual(seen, [(f"https://api.github.com/repos/{self.REPO}/contents/?ref=ledger", "t")])


# ---------------------------------------------------------------------------------------------- the driver
def _games(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, ["season", "game_type", "week", "result", "home_score"])
        w.writeheader()
        for s, wk, done in rows:
            w.writerow({"season": s, "game_type": "REG", "week": wk, "result": "3" if done else "",
                        "home_score": "20" if done else ""})


def _wf(d, pos, weeks, seasons=(2021, 2022, 2023, 2024, 2025, 2026), inputs=None):
    """A keyed walk-forward file; inputs: its extra-inputs tag (default: the position's current
    blend_model.INPUT_EXTRA, as a rebuilt file carries; () for none, as the bake-off's frozen units)."""
    import blend_model as BM
    Path(d).mkdir(parents=True, exist_ok=True)
    params = {n: {str(s): "k" for s in seasons} for n in TW.CHOSEN}
    extra = list(BM.INPUT_EXTRA.get(pos, ())) if inputs is None else list(inputs)
    tag = dict(BM.input_tag(pos), extra=extra)            # input_tag's shape (rank_extra too where RANK_RET_POS is on)
    week = {"inputs": dict(tag)} if extra or "rank_extra" in tag else {}   # each week's own tag, as extend writes it
    st = {"format": 1, "pos": pos, "series": {}, "weeks": {f"{s}|{w}": dict(week) for s, w in weeks},
          "params": params}
    if extra or "rank_extra" in tag:
        st["inputs"] = dict(tag)
    (Path(d) / f"{pos}.json.gz").write_bytes(gzip.compress(json.dumps(st).encode(), mtime=0))


def _export(models, pos, season, week, tag="x"):
    d = Path(models) / f"blend_{pos}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "export.json").write_text(json.dumps({"season": season, "week": week, "pos": pos, "tag": tag}))
    (d / "L2.json").write_text(tag)


def _npz(path, seasons):
    """An .npz with a 0-d unicode `meta` as np.savez writes it (header v1), written without numpy."""
    import zipfile
    text = json.dumps({"members": {str(s): ["L2", "M1"] for s in seasons}})
    head = "{'descr': '<U%d', 'fortran_order': False, 'shape': (), }" % len(text)
    head += " " * (63 - (10 + len(head)) % 64) + "\n"
    raw = b"\x93NUMPY\x01\x00" + len(head).to_bytes(2, "little") + head.encode("latin1") + text.encode("utf-32-le")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("meta.npy", raw)


def _branch(d, wf_weeks=range(2, 13), export=(2026, 13), seasons=(2025, 2026), picks=(2025, 2026)):
    b = Path(d)
    for p in TW.POSITIONS:
        _wf(b / "wf", p, [(2026, w) for w in wf_weeks], seasons)
        if export:
            _export(b / "models", p, *export)
    _npz(b / "bakeoff" / "E3" / "RB_2026_final.npz", picks)
    return b



def _real_export(models, pos, season, week, tag="x"):
    """A small export the live loader accepts (blend_model.save; today's champion_version), tagged in its L2 bias."""
    import blend_model as BM
    cols = ["a", "b", "c"] + list(BM.INPUT_EXTRA.get(pos, ()))
    lin = {"kind": "linear", "b": 1.0, "clip": 6.0, "cols": [["a", 0.25, 0.0, 2.0, 4.0]], "calib": None, "tag": tag,
           "fit": {"params": {"lam": 1.0, "penalty": BM.l2_penalty_of(pos)}}}      # as fit_l2 records it
    champ = {"kind": "champion", "names": ["c"], "mu": [0.0], "sd": [1.0], "beta": [2.0, 1.0],
             "beta_mean": [3.0, 1.0], "calib": None, "qb_layer": False}
    mean = {"kind": "mean", "members": ["champ", "L2"], "shift": 0.0, "series": "E6"}
    rank = {"kind": "rank", "b": 5.0, "clip": 6.0, "knots": [], "esh": False,      # every position has a rank member
            "cols": [["ecr_wk_l", 0.0, 0.0, 1.0, -1.0], ["ecr_wk_na", 0.0, 0.0, 1.0, -1.0]]}
    ranked = {"kind": "mean", "members": ["champ", "L2", "R3m"], "shift": 0.0, "series": "R3"}
    exp = {"format": BM.FORMAT, "pos": pos, "season": season, "week": week, "columns": cols, "registry_hash": "r",
           "store_manifest": "m", "champion_version": BM.champion_version(pos),
           "members": {"champ": champ, "L2": lin, "R3m": rank},
           "recipes": {"this_week": {"ranked": ranked, "unranked": mean}, "later": mean}}
    d = Path(models) / f"blend_{pos}"
    if d.exists():
        import shutil
        shutil.rmtree(d)
    BM.save(exp, d)


def _old_penalty(models, pos, penalty):
    """Refit-free copy of an export whose L2 records other penalty multipliers (an export fitted before a penalty
    change), saved through blend_model.save so the manifest still matches: only the penalty check can refuse it."""
    import blend_model as BM
    d = Path(models) / f"blend_{pos}"
    e = json.loads((d / "export.json").read_text())
    members = {n: json.loads((d / f"{n}.json").read_text()) for n in ("champ", "L2", "R3m")}
    members["L2"]["fit"]["params"]["penalty"] = penalty
    BM.save({**e, "members": members}, d)


def _tag(models, pos):
    return json.loads((Path(models) / f"blend_{pos}" / "L2.json").read_text()).get("tag")


class Driver(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        TW.unpin()
        self.tmp.cleanup()

    def test_graded_week_is_the_last_week_with_every_game_finished(self):
        g = self.d / "games.csv"
        _games(g, [(2025, 1, True), (2026, 11, True), (2026, 12, True), (2026, 12, True), (2026, 13, True),
                   (2026, 13, False), (2026, 14, False)])
        self.assertEqual(TW.graded_week(g), (2026, 12))
        self.assertEqual(TW.graded_week(g, 2025), (2025, 1))

    def test_todo_weeks_from_the_first_gap(self):
        _wf(self.d, "RB", [(2026, w) for w in range(2, 12)] + [(2025, 18)])
        self.assertEqual(TW.todo_weeks("RB", 2026, 11, self.d), [])
        self.assertEqual(TW.todo_weeks("RB", 2026, 12, self.d), [12])
        self.assertEqual(TW.todo_weeks("RB", 2026, 14, self.d), [12, 13, 14])
        _wf(self.d, "WR", [(2026, w) for w in (2, 3, 5)])
        self.assertEqual(TW.todo_weeks("WR", 2026, 6, self.d), [4, 5, 6])
        with self.assertRaises(SystemExit):
            TW.todo_weeks("TE", 2026, 12, self.d)       # no store: restore it, never refit blind

    def test_up_to_date_needs_every_export_and_the_walk_forward_week(self):
        models, wf = self.d / "models", self.d / "wf"
        for p in TW.POSITIONS:
            _export(models, p, 2026, 13)
            _wf(wf, p, [(2026, w) for w in range(2, 13)])
        with mock.patch.object(TW, "MODELS", models), mock.patch.object(TW, "WF", wf):
            self.assertTrue(TW.up_to_date(2026, 12))
            self.assertFalse(TW.up_to_date(2026, 13))
            _export(models, "TE", 2026, 12)
            self.assertFalse(TW.up_to_date(2026, 12))

    def test_pin_last_week_changes_what_readers_see_and_nothing_on_disk(self):
        cal = ROOT / "scripts" / "calibrate.py"
        before = cal.read_bytes()
        TW.pin_last_week(2026, 15)
        self.assertRegex(cal.read_text(), r"(?m)^LAST_WEEK = \{2026: 15\}$")
        self.assertEqual(cal.read_bytes(), before)
        other = self.d / "calibrate.py"
        other.write_text("LAST_WEEK = {2026: 3}\n")
        self.assertEqual(other.read_text(), "LAST_WEEK = {2026: 3}\n")   # another file of that name: untouched
        TW.unpin()
        self.assertEqual(cal.read_bytes(), before)

    def test_pin_reaches_the_champion_config_in_a_fresh_process(self):
        code = ("import sys; sys.path[:0] = ['scripts', 'scripts/dev']\n"
                "import train_weekly as TW\nTW.pin_last_week(2026, 9)\n"
                "import features_store as FS\nFS.discover()\n"
                "print(TW.check_pinned(2026, 9), sys.modules['fsg_champ'].Config().last_week)\n")
        p = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn("['fsg_champ'] {2026: 9}", p.stdout)

    def test_matrices_step_refuses_mostly_empty_extra_columns(self):
        """Review S4: the matrices step refuses a matrix whose extra input columns are over 50% empty (and one
        without them), so a store that lost the inputs never reaches the fits."""
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed (the deploy gate)")
        import blend_model as BM
        extra = list(BM.INPUT_EXTRA["WR"])
        rb = list(BM.INPUT_EXTRA["RB"])                    # RB's derived inputs (blend RB round)

        def mat(nan_share, cols=None):
            cols = cols or ["a"] + extra + rb
            X = np.ones((10, len(cols)))
            X[: int(10 * nan_share), 1] = np.nan          # the first extra column
            return SimpleNamespace(X=X, ci={c: i for i, c in enumerate(cols)})

        def run(m):
            fake = SimpleNamespace(build=lambda p, out=None: None, Mat=lambda p, root=None: m)
            with mock.patch.dict(sys.modules, {"data": fake}):
                return TW.step("matrices", 2026, 12)

        out = run(mat(0.5))                                    # half empty: allowed
        self.assertEqual(out["WR"]["extra_null"][extra[0]], 0.5)
        with self.assertRaises(SystemExit) as e:
            run(mat(0.6))
        self.assertIn("mostly empty", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            run(mat(0.0, ["a"] + extra[1:] + rb))
        self.assertIn("lacks the input columns", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            run(mat(0.0, ["a"] + extra))                       # RB's derived columns missing
        self.assertIn("RB matrix lacks", str(e.exception))

    def test_every_train_blend_call_uses_the_job_matrix(self):
        calls = []
        fake = SimpleNamespace(
            Inputs=lambda pos, root=None, wf_dir=None: calls.append(("Inputs", pos, root)) or pos,
            extend=lambda pos, s, w, root=None, wf_dir=None, I=None, force=False:
                calls.append(("extend", pos, s, w, root, force)),
            current=lambda s, w, positions=(), out=None, root=None: calls.append(("current", s, w, root)) or {})
        with mock.patch.dict(sys.modules, {"train_blend": fake}), \
                mock.patch.object(TW, "todo_weeks", lambda p, s, w: [w - 1, w]):
            TW.step("extend", 2026, 12)
            TW.step("extend", 2026, 12, force=True)
            TW.step("current", 2026, 12)
        self.assertTrue(calls)
        for c in calls:
            root = c[2] if c[0] == "Inputs" else c[4] if c[0] == "extend" else c[3]
            self.assertEqual(Path(root), TW.MAT, c)
        ext = [c for c in calls if c[0] == "extend"]
        self.assertEqual([(c[3], c[5]) for c in ext[:3]], [(11, False), (12, False), (11, False)])
        self.assertIn(("current", 2026, 13, TW.MAT), calls)          # fitted as of the week after the graded one

    def test_refresh_fails_on_a_required_file_and_keeps_the_old_copy(self):
        (self.d / "stats_player_week_2026.csv").write_text("old")

        def get(url, tries=4):
            if "stats_player_week" in url:
                raise urllib.error.URLError("down")
            raise urllib.error.HTTPError(url, 404, "nf", {}, None)
        with mock.patch("sources._get", get), mock.patch.object(TW, "refresh_list", lambda s, w: [
                ("ftn_charting_2026.csv", "u/ftn", False),
                ("stats_player_week_2026.csv", "u/stats_player_week", True)]):
            with self.assertRaises(RuntimeError):
                TW.refresh(2026, 12, self.d)
        self.assertEqual((self.d / "stats_player_week_2026.csv").read_text(), "old")

    def test_refresh_needs_sleeper_lines_for_every_graded_week(self):
        def get(url, tries=4):
            return (b"[]" if url.endswith("/3?season_type=regular") else b'[{"player_id": "1"}]'), {}
        with mock.patch("sources._get", get), mock.patch.object(TW, "refresh_list", lambda s, w: []):
            self.assertEqual(TW.refresh(2026, 2, self.d)["files"], 2)
            with self.assertRaises(RuntimeError):
                TW.refresh(2026, 3, self.d)

    def test_refresh_list_covers_the_current_season_sources(self):
        names = {n for n, _, _ in TW.refresh_list(2026, 12)}
        for n in ("stats_player_week_2026.csv", "snap_counts_2026.csv", "injuries_2026.csv", "roster_weekly_2026.csv",
                  "depth_charts_2026.csv", "play_by_play_2026.csv.gz", "games.csv", "advstats_week_rec_2026.csv"):
            self.assertIn(n, names)

    def test_check_inputs_needs_row_files_and_stats_through_the_week(self):
        with open(self.d / "stats_player_week_2026.csv", "w") as fh:
            fh.write("season,week,season_type\n2026,11,REG\n")
        for w in range(2, 13):
            (self.d / f"matrix_rows_2026_{w:02d}.json").write_text("[]")
        with self.assertRaises(SystemExit):
            TW.check_inputs(2026, 12, self.d)           # stats stop at week 11
        with open(self.d / "stats_player_week_2026.csv", "a") as fh:
            fh.write("2026,12,REG\n")
        TW.check_inputs(2026, 12, self.d)
        (self.d / "matrix_rows_2026_07.json").unlink()
        with self.assertRaises(SystemExit):
            TW.check_inputs(2026, 12, self.d)

    def test_store_round_trip_through_the_branch(self):
        cache, branch, models = self.d / "cache", self.d / "branch", self.d / "models"
        for p in TW.POSITIONS:
            _wf(cache / "blend" / "wf", p, [(2026, 2)])
            _export(models, p, 2026, 13)
        (cache / "bakeoff" / "E3").mkdir(parents=True)
        (cache / "bakeoff" / "champ.json.gz").write_bytes(b"c")
        (cache / "bakeoff" / "E3" / "RB_2026_final.npz").write_bytes(b"e")
        (cache / "fstore").mkdir()
        for n in ("lb_2025.jsonl.gz", "bm_2025.jsonl.gz", "pw_2025__legacy.jsonl.gz", "manifest.json"):
            (cache / "fstore" / n).write_bytes(n.encode())
        (cache / "defrates_pbp_2025.json").write_bytes(b"d")
        (cache / f"defrates_pbp_{TW.current_season()}.json").write_bytes(b"now")   # the current season: not frozen
        (cache / "stats_player_week_2025.csv").write_bytes(b"s")       # not a store
        TW.save_store(branch, cache, models)
        self.assertEqual(sorted(p.name for p in (branch / "facts").iterdir()), ["defrates_pbp_2025.json"])
        self.assertTrue((branch / "wf" / "RB.json.gz").exists())
        self.assertTrue((branch / "models" / "blend_WR" / "export.json").exists())
        self.assertEqual(sorted(p.name for p in (branch / "fstore").iterdir()), ["bm_2025.jsonl.gz", "lb_2025.jsonl.gz"])
        fresh = self.d / "fresh"
        got = TW.restore_store(branch, fresh)
        self.assertEqual(len(got), 8)
        self.assertEqual((fresh / "defrates_pbp_2025.json").read_bytes(), b"d")
        self.assertEqual((fresh / "bakeoff" / "champ.json.gz").read_bytes(), b"c")
        self.assertEqual((fresh / "fstore" / "bm_2025.jsonl.gz").read_bytes(), b"bm_2025.jsonl.gz")
        self.assertEqual(TW.wf_weeks("TE", 2026, fresh / "blend" / "wf"), {2})
        before = sorted(str(p) for p in branch.rglob("*"))
        (cache / "bakeoff" / "champ.json.gz").unlink()
        with self.assertRaises(SystemExit):
            TW.save_store(branch, cache, models)          # a missing store is never saved over the branch's
        self.assertEqual(sorted(str(p) for p in branch.rglob("*")), before)

    # ---- preflight (M2): before the libraries, caches or downloads
    def test_preflight_stops_at_once_without_a_store(self):
        with self.assertRaises(SystemExit) as e:
            TW.preflight(self.d / "empty", 2026, 13)
        self.assertIn("seed the blend-train branch", str(e.exception))
        b = _branch(self.d / "b")
        (b / "wf" / "WR.json.gz").unlink()
        with self.assertRaises(SystemExit) as e:
            TW.preflight(b, 2026, 13)
        self.assertIn("seed the blend-train branch", str(e.exception))
        (b / "bakeoff" / "E3" / "RB_2026_final.npz").unlink()
        _wf(b / "wf", "WR", [(2026, 2)])
        with self.assertRaises(SystemExit) as e:
            TW.preflight(b, 2026, 13)
        self.assertIn("no RB family picks", str(e.exception))

    def test_preflight_refuses_a_walk_forward_file_fitted_without_the_extra_inputs(self):
        """blendfix round: WR's members read the expected starter's quality columns; a file fitted without them
        (the old design) must be rebuilt, never extended (two designs in one shift)."""
        import blend_model as BM
        self.assertTrue(BM.INPUT_EXTRA.get("WR"))
        b = _branch(self.d / "b")
        with mock.patch.object(TW, "up_to_date", lambda *a, **k: False):
            self.assertTrue(TW.preflight(b, 2026, 13)["todo"])
            _wf(b / "wf", "WR", [(2026, w) for w in range(2, 13)], (2025, 2026), inputs=())
            with self.assertRaises(SystemExit) as e:
                TW.preflight(b, 2026, 13)
            self.assertIn("rebuild_wf.py", str(e.exception))
            _wf(b / "wf", "RB", [(2026, w) for w in range(2, 13)], (2025, 2026), inputs=("qb_good",))
            with self.assertRaises(SystemExit):
                TW.check_wf_inputs("RB", b / "wf")     # a tag the position doesn't read is refused too

    def test_preflight_refuses_a_week_extended_by_older_code(self):
        """Review B1: older code extending a tagged file keeps the file's tag but writes a week entry without its
        own; the preflight names the week and refuses the file. With WR's rank member reading the returns
        (blend_model.RANK_RET_POS on) the rank member's check names the week first."""
        import blend_model as BM
        for switch, words in (((), "older code"), (("WR",), "rank member")):
            with mock.patch.object(BM, "RANK_RET_POS", switch):
                b = _branch(self.d / f"b{len(switch)}")
                f = b / "wf" / "WR.json.gz"
                st = json.loads(gzip.decompress(f.read_bytes()))
                st["weeks"]["2026|13"] = {"source": "extend", "rows": 5}
                f.write_bytes(gzip.compress(json.dumps(st).encode(), mtime=0))
                with mock.patch.object(TW, "up_to_date", lambda *a, **k: False):
                    with self.assertRaises(SystemExit) as e:
                        TW.preflight(b, 2026, 14)
            self.assertIn("2026|13", str(e.exception))
            self.assertIn(words, str(e.exception))

    def test_verify_needs_the_extra_inputs_in_a_new_export(self):
        import blend_model as BM
        cols = list(BM.INPUT_EXTRA["WR"]) + ["a"]
        TW.check_export_inputs("WR", {"columns": cols})
        TW.check_export_inputs("RB", {"columns": list(BM.INPUT_EXTRA["RB"]) + ["a"]})
        with self.assertRaises(SystemExit):
            TW.check_export_inputs("RB", {"columns": ["a"]})     # RB's derived inputs (blend RB round)
        with self.assertRaises(SystemExit) as e:
            TW.check_export_inputs("WR", {"columns": cols[1:]})
        self.assertIn(cols[0], str(e.exception))

    def test_preflight_nothing_to_fit_outside_the_season_window(self):
        with mock.patch.object(TW, "fresh_games", side_effect=AssertionError("no download needed")):
            for w in (0, 1, 17, 18):
                r = TW.preflight(self.d / "no-branch-needed", 2026, w)
                self.assertFalse(r["todo"], w)
                self.assertIn("nothing to fit", r["why"])
        g = self.d / "games.csv"
        _games(g, [(2026, w, True) for w in range(1, 19)])
        self.assertFalse(TW.preflight(self.d / "x", games=g)["todo"])     # after Week 18: off-season
        _games(g, [(2027, 1, True), (2027, 2, False)])
        r = TW.preflight(self.d / "x", games=g)
        self.assertEqual((r["season"], r["week"], r["todo"]), (2027, 1, False))   # before Week 2

    def test_preflight_new_season_not_set_up_stops_with_the_fix(self):
        b = _branch(self.d / "b")
        with self.assertRaises(SystemExit) as e:
            TW.preflight(b, 2027, 3)
        self.assertIn("season 2027 isn't set up", str(e.exception))
        b2 = _branch(self.d / "b2", seasons=(2026, 2027), picks=(2026,))
        with self.assertRaises(SystemExit) as e:
            TW.preflight(b2, 2027, 3)
        self.assertIn("no RB family picks for 2027", str(e.exception))
        b3 = _branch(self.d / "b3", wf_weeks=(), seasons=(2026, 2027), picks=(2026, 2027))
        r = TW.preflight(b3, 2027, 3, games=None)
        self.assertTrue(r["todo"])                      # set up, no weeks yet: extend from week 2

    def test_preflight_up_to_date_and_todo(self):
        b = _branch(self.d / "b")
        with mock.patch.object(TW, "MODELS", self.d / "main_models"):
            self.assertFalse(TW.preflight(b, 2026, 12)["todo"])          # exports as of 13, wf through 12
            self.assertTrue(TW.preflight(b, 2026, 12, force=True)["todo"])
            r = TW.preflight(b, 2026, 13)
            self.assertTrue(r["todo"])
            self.assertIn("'RB': [13]", r["why"])
            # main's newer export counts too (the overlay keeps the newest)
            for p in TW.POSITIONS:
                _export(self.d / "main_models", p, 2026, 14)
            _branch(self.d / "b", wf_weeks=range(2, 14))
            self.assertFalse(TW.preflight(b, 2026, 13)["todo"])

    def test_preflight_cli_writes_the_step_outputs(self):
        b = _branch(self.d / "b")
        out = self.d / "gh_out"
        with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}), \
                mock.patch.object(TW, "MODELS", self.d / "none"):
            self.assertEqual(TW.main(["preflight", str(b), "--season", "2026", "--week", "13"]), 0)
        self.assertEqual(out.read_text(), "todo=true\nseason=2026\nweek=13\n")

    def test_family_pick_seasons_reads_numpys_npz(self):
        _npz(self.d / "a.npz", (2021, 2026))
        self.assertEqual(TW.family_pick_seasons(self.d / "a.npz"), {2021, 2026})
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed (the hand-written file above is the check)")
        meta = json.dumps({"members": {"2024": ["L2"], "2026": ["M1", "L3"]}})
        np.savez(self.d / "b.npz", meta=np.array(meta), idx=np.arange(3))
        self.assertEqual(TW.family_pick_seasons(self.d / "b.npz"), {2024, 2026})

    def test_run_checks_the_store_before_any_step(self):
        with mock.patch.object(TW, "WF", self.d / "nowf"), \
                mock.patch.object(TW, "run_child", side_effect=AssertionError("no step may run")):
            with self.assertRaises(SystemExit):
                TW.run(2026, 13, report=None)

    def test_last_fit_week_is_the_leagues_last_week(self):
        m = re.search(r"^LAST_REG_WEEK = (\d+)", (ROOT / "scripts" / "model.py").read_text(), re.M)
        self.assertEqual(int(m.group(1)), TW.LAST_FIT_WEEK)

    def test_overlay_takes_the_branch_only_when_newer(self):
        main, branch = self.d / "main", self.d / "branch"
        _real_export(main, "RB", 2026, 13, "main")
        _real_export(branch, "RB", 2026, 14, "branch")
        _real_export(main, "WR", 2026, 14, "main")
        _real_export(branch, "WR", 2026, 14, "branch")    # a tie keeps main's
        _real_export(branch, "TE", 2026, 14, "branch")    # main has none
        out = TW.overlay(branch, main, build=(2026, 14))
        self.assertTrue(out["RB"].startswith("branch"), out)
        self.assertTrue(out["WR"].startswith("kept"))
        self.assertTrue(out["TE"].startswith("branch"))
        self.assertEqual(_tag(main, "RB"), "branch")
        self.assertEqual(_tag(main, "WR"), "main")
        self.assertFalse(any(p.name.startswith(".blend_") for p in main.iterdir()))

    def test_overlay_keeps_main_when_the_live_loader_refuses_the_branch(self):
        main, branch = self.d / "main", self.d / "branch"
        for p in TW.POSITIONS:
            _real_export(main, p, 2026, 13, "main")
            _real_export(branch, p, 2026, 14, "branch")
        m = branch / "blend_RB" / "L2.json"                 # a corrupted member file: sha256 mismatch
        m.write_text(m.read_text().replace("0.25", "0.26"))
        e = json.loads((branch / "blend_WR" / "export.json").read_text())
        e["champion_version"] = "an older champion"           # own_model changed since the fit
        (branch / "blend_WR" / "export.json").write_text(json.dumps(e))
        (branch / "blend_TE" / "export.json").write_text("{not json")
        before = {p: sorted((main / f"blend_{p}").iterdir()) for p in TW.POSITIONS}
        out = TW.overlay(branch, main, build=(2026, 14))
        self.assertIn("refused: ExportMismatch", out["RB"])
        self.assertIn("does not match the manifest", out["RB"])
        self.assertIn("champion_version", out["WR"])
        self.assertIn("unreadable", out["TE"])
        for p in TW.POSITIONS:
            self.assertTrue(out[p].startswith("kept (2026, 13)"), out[p])
            self.assertEqual(_tag(main, p), "main")
            self.assertEqual(sorted((main / f"blend_{p}").iterdir()), before[p])
            self.assertEqual(TW.check_export(main / f"blend_{p}", p, (2026, 14)), [])   # main's still loads
        self.assertFalse(any(p.name.startswith(".blend_") for p in main.iterdir()))

    def test_overlay_refuses_a_newer_export_fitted_without_the_extra_inputs(self):
        """Review S3: an old-style WR/TE export (no extra input columns) newer than data/models is refused with a
        plain reason, never served with the inputs silently off."""
        import blend_model as BM
        main, branch = self.d / "main", self.d / "branch"
        for p in TW.POSITIONS:
            _real_export(main, p, 2026, 13, "main")
            _real_export(branch, p, 2026, 14, "branch")
        e = json.loads((branch / "blend_WR" / "export.json").read_text())
        e["columns"] = [c for c in e["columns"] if c not in BM.INPUT_EXTRA["WR"]]
        BM.save({**e, "members": {n: json.loads((branch / "blend_WR" / f"{n}.json").read_text())
                                  for n in ("champ", "L2", "R3m")}}, branch / "blend_WR")
        with self.assertRaises(SystemExit):
            TW.check_export(branch / "blend_WR", "WR", (2026, 14))
        out = TW.overlay(branch, main, build=(2026, 14))
        self.assertTrue(out["WR"].startswith("kept (2026, 13)"), out["WR"])
        self.assertIn("lacks the input columns", out["WR"])
        self.assertEqual(_tag(main, "WR"), "main")
        self.assertTrue(out["RB"].startswith("branch") and out["TE"].startswith("branch"), out)

    def test_overlay_refuses_a_newer_export_fitted_with_other_penalties(self):
        """Review should-fix 1 (gap-wr): a newer branch WR export whose L2 was fitted with other penalty multipliers
        (e.g. before the long-view penalty) is refused by check_export and main's export kept."""
        main, branch = self.d / "main", self.d / "branch"
        for p in TW.POSITIONS:
            _real_export(main, p, 2026, 13, "main")
            _real_export(branch, p, 2026, 14, "branch")
        _old_penalty(branch, "WR", {"qd_x": 0.01})
        with self.assertRaises(SystemExit):
            TW.check_export(branch / "blend_WR", "WR", (2026, 14))
        out = TW.overlay(branch, main, build=(2026, 14))
        self.assertTrue(out["WR"].startswith("kept (2026, 13)"), out["WR"])
        self.assertIn("penalties", out["WR"])
        self.assertEqual(_tag(main, "WR"), "main")
        self.assertTrue(out["RB"].startswith("branch") and out["TE"].startswith("branch"), out)

    def test_overlay_skips_an_export_dated_after_the_builds_week(self):
        main, branch = self.d / "main", self.d / "branch"
        for p in TW.POSITIONS:
            _real_export(main, p, 2026, 13, "main")
            _real_export(branch, p, 2026, 15, "branch")      # e.g. a --week 14 build after Tuesday's fit for 15
        out = TW.overlay(branch, main, build=(2026, 14))
        for p in TW.POSITIONS:
            self.assertIn("after the build's week", out[p])
            self.assertEqual(_tag(main, p), "main")
        out = TW.overlay(branch, main, build=None)            # week unknown: the loader's other checks only
        self.assertTrue(all(v.startswith("branch") for v in out.values()), out)

    def test_overlay_cli_takes_the_build_week_and_logs(self):
        main, branch = self.d / "main", self.d / "branch"
        _real_export(main, "RB", 2026, 13, "main")
        _real_export(branch, "RB", 2026, 15, "branch")
        with mock.patch.object(TW, "MODELS", main), mock.patch("builtins.print") as pr:
            self.assertEqual(TW.main(["overlay", str(branch), "--season", "2026", "--week", "14"]), 0)
        said = " ".join(str(a) for c in pr.call_args_list for a in c.args)
        self.assertIn("build week (2026, 14)", said)
        self.assertIn("blend_RB: kept (2026, 13) (branch (2026, 15) is after the build's week", said)

    def test_build_week_is_the_boards_pick_week(self):
        from datetime import datetime, timezone
        g = self.d / "games.csv"
        with open(g, "w", newline="") as fh:
            w = csv.DictWriter(fh, ["season", "game_type", "week", "gameday", "gametime"])
            w.writeheader()
            for s, wk, day in ((2026, 13, "2026-12-06"), (2026, 14, "2026-12-13"), (2027, 1, "2027-09-09"),
                               (2026, 1, "2026-09-10")):
                w.writerow({"season": s, "game_type": "REG", "week": wk, "gameday": day, "gametime": "13:00"})
        self.assertEqual(TW.build_week(self.d, datetime(2026, 12, 8, tzinfo=timezone.utc)), (2026, 14))
        self.assertEqual(TW.build_week(self.d, datetime(2026, 12, 6, 12, tzinfo=timezone.utc)), (2026, 13))
        self.assertEqual(TW.build_week(self.d, datetime(2027, 2, 1, tzinfo=timezone.utc)), (2027, 1))
        self.assertIsNone(TW.build_week(self.d / "none"))

    def test_check_export_matches_the_live_loader(self):
        """overlay's check_export passes blend_model.load what blend_live.load_models passes it."""
        import blend_live as BL
        import blend_model as BM
        seen = []

        def fake(src, expect=None, build=None, warnings=None):
            seen.append((Path(src).name, expect, build))
            raise BM.ExportMismatch("stop")
        with mock.patch.object(BM, "load", fake):
            BL.load_models(["TE"], 2026, 14)
            with self.assertRaises(BM.ExportMismatch):
                TW.check_export(self.d / "blend_TE", "TE", (2026, 14))
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0], seen[1])

    def test_verify_applies_the_live_loaders_checks(self):
        """S4: verify refuses what the board would refuse (champion_version included), so it is never committed."""
        import blend_model as BM
        models = self.d / "models"
        for p in TW.POSITIONS:
            _real_export(models, p, 2026, 13)
        wf = self.d / "wf"
        with mock.patch.object(TW, "MODELS", models), mock.patch.object(BM, "MODELS", models), \
                mock.patch.object(TW, "WF", wf):
            out = TW.step("verify", 2026, 12)
            self.assertTrue(all(out[p]["loaded"] for p in TW.POSITIONS), out)
            _wf(wf, "WR", [(2026, w) for w in range(2, 13)], (2025, 2026))
            TW.step("verify", 2026, 12)
            st = json.loads(gzip.decompress((wf / "WR.json.gz").read_bytes()))
            st["weeks"]["2026|12"].pop("inputs")                # week 12 extended by older code
            (wf / "WR.json.gz").write_bytes(gzip.compress(json.dumps(st).encode(), mtime=0))
            with self.assertRaises(SystemExit) as e:
                TW.step("verify", 2026, 12)
            self.assertIn("2026|12", str(e.exception))
            (wf / "WR.json.gz").unlink()
            e = json.loads((models / "blend_TE" / "export.json").read_text())
            e["champion_version"] = "stale"
            (models / "blend_TE" / "export.json").write_text(json.dumps(e))
            with self.assertRaises(SystemExit) as e:
                TW.step("verify", 2026, 12)
            self.assertIn("TE", str(e.exception))
            self.assertIn("champion_version", str(e.exception))
            _real_export(models, "TE", 2026, 13)
            with self.assertRaises(SystemExit):
                TW.step("verify", 2026, 13)               # as of 13, not 14

    def test_verify_refuses_an_export_fitted_with_other_penalties(self):
        """Review should-fix 2 (gap-wr): verify refuses a new WR export whose L2 records other penalty multipliers,
        which the live loader alone would accept, so it is never committed as current."""
        import blend_model as BM
        models = self.d / "models"
        for p in TW.POSITIONS:
            _real_export(models, p, 2026, 13)
        _old_penalty(models, "WR", {"qd_x": 0.01})
        with mock.patch.object(TW, "MODELS", models), mock.patch.object(BM, "MODELS", models), \
                mock.patch.object(TW, "WF", self.d / "wf"):
            with self.assertRaises(SystemExit) as e:
                TW.step("verify", 2026, 12)
            self.assertIn("WR", str(e.exception))
            self.assertIn("penalties", str(e.exception))
            _real_export(models, "WR", 2026, 13)            # refitted with the current penalties: accepted
            out = TW.step("verify", 2026, 12)
            self.assertTrue(all(out[p]["loaded"] for p in TW.POSITIONS), out)



if __name__ == "__main__":
    unittest.main()
