"""Private assets in CI (offline, standard library; reports/private_assets.md, bars P2 and P5).

Owner, 29 Dec 2026: "move what we want to keep private/proprietary to the private repository as long as it does not
hinder the board builds or go's over action minutes"; option card: "Models, settings, ranks (Recommended)". The
fitted models, fitted settings files and rank history (scripts/assets.py MANIFEST) live on the private repo's
`assets` branch, and the training branch blend-train in the private repo too. These tests hold the public side shut:

(a) no MANIFEST path is tracked, every MANIFEST pattern is git-ignored, and no tracked public file is ignored;
(b) the deployed site carries only the page and the public boards, none of which can be a MANIFEST path;
(c) no actions/upload-artifact path in either workflow covers a MANIFEST path;
(d) in every job that checks the whole repo out and runs Python, `Fetch private assets` comes right after checkout,
    so before every step that reads an asset (gate tests, blend switch, blend-train overlays, build, smoke, live and
    numpy tests, training);
(e) no workflow fetches or pushes blend-train through origin: it goes through $LEDGER_REPO with LEDGER_TOKEN;
(f) no step prints an asset (cat, head, jq ... of a MANIFEST path).

Workflows are read with tests/test_train_workflow.py's YAML-subset reader (CI has no PyYAML).
"""
from __future__ import annotations

import fnmatch
import importlib.util
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import assets  # noqa: E402

_spec = importlib.util.spec_from_file_location("ttw_private", ROOT / "tests" / "test_train_workflow.py")
ttw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ttw)

BOARD = ROOT / ".github" / "workflows" / "board.yml"
TRAIN = ROOT / ".github" / "workflows" / "train_blend.yml"
WORKFLOWS = (BOARD, TRAIN)
ALL_WORKFLOWS = tuple(sorted((ROOT / ".github" / "workflows").glob("*.yml")))   # uploads and prints: every workflow
FETCH_STEP = "Fetch private assets"
SITE_FILES = {"index.html", "data/board.json", "data/boards", "data/teams.json", "data/usage.json"}


def _roots() -> list[str]:
    """Each MANIFEST pattern as a path prefix: 'data/models/**' -> 'data/models', exact paths as they are."""
    return [p[:-3] if p.endswith("/**") else p for p in assets.MANIFEST]


def covers(path: str) -> list[str]:
    """MANIFEST patterns the path (a file, a folder or a glob, as an upload or copy names it) would reach."""
    p = path.strip().rstrip("/")
    if p.startswith("./"):
        p = p[2:]
    if p in ("", ".", "*", "**", "data", "data/*", "data/**", "data/training"):
        return list(assets.MANIFEST)
    hits = []
    for pat, root in zip(assets.MANIFEST, _roots()):
        if (p == root or root.startswith(p + "/") or p.startswith(root + "/")
                or fnmatch.fnmatch(root, p) or fnmatch.fnmatch(p, pat)):
            hits.append(pat)
    return hits


def _git(*args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)


def _code(text: str) -> str:
    return "\n".join(ttw._strip_comment(line) for line in text.splitlines())


def _jobs(path: Path) -> dict:
    return ttw.workflow(path)["jobs"]


def _name(step: dict) -> str:
    return str(step.get("name", step.get("uses", step.get("id", ""))))


@unittest.skipUnless(shutil.which("git") and (ROOT / ".git").exists(), "needs git and the repo's .git")
class Untracked(unittest.TestCase):
    """(a) P2: nothing private in the public index; the ignore rules hide exactly the assets."""

    def test_no_manifest_path_is_tracked(self):
        tracked = _git("ls-files").stdout.splitlines()
        hits = sorted({t for t in tracked for pat in _roots() if t == pat or t.startswith(pat + "/")})
        self.assertEqual(hits, [], "tracked private assets: git rm --cached them (scripts/assets.py push first)")

    def test_every_manifest_pattern_is_ignored(self):
        lines = {ln.strip() for ln in (ROOT / ".gitignore").read_text().splitlines()}
        for pat, root in zip(assets.MANIFEST, _roots()):
            want = root + "/" if pat.endswith("/**") else root
            self.assertIn(want, lines, pat)
            probe = root + "/blend_RB/export.json" if pat.endswith("/**") else root
            r = _git("check-ignore", "-q", "--no-index", probe)
            self.assertEqual(r.returncode, 0, f"{probe} is not ignored")
        self.assertIn("# private assets: scripts/assets.py fetch", (ROOT / ".gitignore").read_text())

    def test_no_tracked_public_file_is_ignored(self):
        r = _git("ls-files", "-ci", "--exclude-standard")
        self.assertEqual(r.stdout.split(), [], "an ignore rule hides a tracked public file")


class Site(unittest.TestCase):
    """(b) P2: the Pages artifact is _site, and _site gets only the page and the public boards."""

    def test_assemble_site_copies_only_public_files(self):
        _, step = ttw.step_named(ttw.workflow(BOARD), "build", "Assemble site")
        copied = set()
        for line in _code(step["run"]).splitlines():
            m = re.search(r"\bcp\s+(?:-\w+\s+)*(\S+)\s+_site", line)
            if m:
                copied.add(m.group(1))
            self.assertNotRegex(line, r"\b(rsync|tar|mv|ln)\b", line)
        self.assertEqual(copied, SITE_FILES)
        for c in copied:
            self.assertEqual(covers(c), [], c)
        pages = [s for s in ttw.steps(ttw.workflow(BOARD), "build")
                 if str(s.get("uses", "")).startswith("actions/upload-pages-artifact")]
        self.assertEqual([s["with"]["path"] for s in pages], ["_site"])

    def test_site_files_are_never_manifest_paths(self):
        for f in SITE_FILES:
            self.assertFalse(any(f == r or f.startswith(r + "/") or r.startswith(f + "/") for r in _roots()), f)


class Uploads(unittest.TestCase):
    """(c) P2: an artifact of a public repo can be downloaded by anyone, so no upload carries an asset."""

    def test_covers_catches_the_obvious(self):
        for bad in ("data/models", "data/models/", "data", ".", "data/sim_params.json", "data/*.json",
                    "data/models/blend_RB", "data/training/ecr_hist.json.gz"):
            self.assertTrue(covers(bad), bad)
        for ok in (".cache/blend/train_weekly.json", "_site", "data/board.json", "data/boards"):
            self.assertEqual(covers(ok), [], ok)

    def test_no_upload_artifact_path_covers_a_manifest_path(self):
        n = 0
        for wf in ALL_WORKFLOWS:
            for job, spec in _jobs(wf).items():
                for s in spec.get("steps", []):
                    if str(s.get("uses", "")).startswith(("actions/upload-artifact", "actions/upload-pages-artifact")):
                        for p in str(s.get("with", {}).get("path", "")).split():
                            n += 1
                            self.assertEqual(covers(p), [], f"{wf.name} {job} {_name(s)}: {p}")
        self.assertGreaterEqual(n, 2)       # the run report and the Pages artifact at least


class FetchFirst(unittest.TestCase):
    """(d) P5: every asset reader runs after the fetch."""

    @staticmethod
    def _needs_fetch(spec: dict) -> bool:
        """A job that checks the whole repo out (no sparse checkout) and runs Python reads assets."""
        st = spec.get("steps", [])
        co = [s for s in st if str(s.get("uses", "")).startswith("actions/checkout")]
        if not co or "sparse-checkout" in (co[0].get("with") or {}):
            return False
        return any(re.search(r"\bpython3?\b", str(s.get("run", ""))) for s in st)

    def test_fetch_comes_right_after_checkout_in_every_reading_job(self):
        seen = []
        for wf in WORKFLOWS:
            for job, spec in _jobs(wf).items():
                if not self._needs_fetch(spec):
                    continue
                st = spec["steps"]
                names = [_name(s) for s in st]
                self.assertIn(FETCH_STEP, names, f"{wf.name} {job}: no '{FETCH_STEP}' step")
                i_co = next(i for i, s in enumerate(st) if str(s.get("uses", "")).startswith("actions/checkout"))
                i_f = names.index(FETCH_STEP)
                self.assertEqual(i_f, i_co + 1, f"{wf.name} {job}: the fetch must follow checkout at once")
                f = st[i_f]
                self.assertEqual(f["run"].strip(), "python3 scripts/assets.py fetch")    # soft: never --strict
                self.assertEqual(f["env"]["LEDGER_TOKEN"], "${{ secrets.LEDGER_TOKEN }}")
                self.assertNotIn("if", f)
                self.assertNotIn("continue-on-error", f)     # fetch exits 0 on its own when it can't fetch
                for i, s in enumerate(st):
                    if i < i_f and "run" in s:
                        self.fail(f"{wf.name} {job}: '{names[i]}' runs before the fetch")
                seen.append(f"{wf.name}:{job}")
        self.assertEqual(set(seen), {"board.yml:build", "board.yml:live-tests", "board.yml:numpy-tests",
                                     "board.yml:smoke-breaks", "train_blend.yml:train"})

    def test_named_readers_come_after_the_fetch(self):
        wf = ttw.workflow(BOARD)
        i_f, _ = ttw.step_named(wf, "build", FETCH_STEP)
        for n in ("Offline tests (gate)", "Blend switch", "Training branch from the private repo",
                  "Blend exports from the training branch", "Line-estimate params from the training branch",
                  "Season guard state from the training branch", "Build data/board.json", "Browser smoke test"):
            i, _ = ttw.step_named(wf, "build", n)
            self.assertLess(i_f, i, n)
        tw = ttw.workflow(TRAIN)
        i_f, _ = ttw.step_named(tw, "train", FETCH_STEP)
        for n in ("Check out the training branch", "Preflight", "Stores from the training branch", "Train",
                  "Commit the exports", "Push the fitted assets"):
            i, _ = ttw.step_named(tw, "train", n)
            self.assertLess(i_f, i, n)

    def test_assets_fetched_from_the_private_repo_without_a_new_secret(self):
        for wf in WORKFLOWS:
            text = wf.read_text()
            self.assertEqual(sorted(set(re.findall(r"secrets\.(\w+)", text))), ["LEDGER_TOKEN"], wf.name)
            self.assertEqual(ttw.workflow(wf)["env"]["LEDGER_REPO"], "louis-swanepoel1/nfl_fantasy_ledger")
        self.assertEqual(assets.DEFAULT_REPO, "louis-swanepoel1/nfl_fantasy_ledger")

    def test_training_pushes_its_fitted_assets_after_the_commit(self):
        tw = ttw.workflow(TRAIN)
        i_c, c = ttw.step_named(tw, "train", "Commit the exports")
        i_p, p = ttw.step_named(tw, "train", "Push the fitted assets")
        self.assertLess(i_c, i_p)
        self.assertEqual(p["if"], c["if"])           # a full run, from main, with work done
        self.assertTrue(p["run"].startswith("python3 scripts/assets.py push"))
        self.assertEqual(p["env"]["LEDGER_TOKEN"], "${{ secrets.LEDGER_TOKEN }}")
        self.assertEqual(tw["permissions"], {"contents": "read"})     # nothing goes to this public repo


class PrivateTrainingBranch(unittest.TestCase):
    """(e) P5: blend-train is read and pushed only in the private repo."""

    def test_no_origin_blend_train(self):
        for wf in WORKFLOWS:
            code = _code(wf.read_text())
            self.assertNotRegex(code, r"\borigin\b[^\n]*blend-train", wf.name)
            self.assertNotRegex(code, r"blend-train[^\n]*\borigin\b", wf.name)
            self.assertNotIn("origin/blend-train", code, wf.name)

    def test_every_blend_train_fetch_or_push_goes_through_the_private_repo(self):
        n = 0
        for wf in WORKFLOWS:
            for line in re.findall(r"(?<![\w-])git(?:\s+-c\s+\S+)*\s+(?:fetch|push|ls-remote|pull|clone)\b[^\n]*",
                                   _code(wf.read_text())):
                if "blend-train" in line:
                    n += 1
                    self.assertIn('"https://x-access-token:${LEDGER_TOKEN}@github.com/${LEDGER_REPO}.git"', line)
                    self.assertIn("-c http.https://github.com/.extraheader=", line)
        self.assertEqual(n, 3)       # board.yml's one fetch; train_blend.yml's fetch and push

    def test_board_reads_the_fetched_ref_in_its_three_steps(self):
        wf = ttw.workflow(BOARD)
        i_t, t = ttw.step_named(wf, "build", "Training branch from the private repo")
        self.assertIn("+blend-train:refs/private/blend-train", t["run"])
        self.assertTrue(t.get("continue-on-error"))
        self.assertEqual(t["env"]["LEDGER_TOKEN"], "${{ secrets.LEDGER_TOKEN }}")
        for n in ("Blend exports from the training branch", "Line-estimate params from the training branch",
                  "Season guard state from the training branch"):
            i, s = ttw.step_named(wf, "build", n)
            self.assertLess(i_t, i, n)
            self.assertIn("BT=refs/private/blend-train", s["run"], n)
            self.assertNotRegex(s["run"], r"\bgit\s+fetch\b", n)
            self.assertIn("no blend-train branch", s["run"].replace("none on blend-train", "no blend-train branch"))

    def test_without_a_token_the_branch_step_says_so_and_passes(self):
        _, t = ttw.step_named(ttw.workflow(BOARD), "build", "Training branch from the private repo")
        r = subprocess.run(["bash", "-e", "-c", t["run"]], env={"PATH": "/usr/bin:/bin", "LEDGER_TOKEN": ""},
                           capture_output=True, text=True, timeout=30, cwd=ROOT)
        self.assertEqual(r.returncode, 0)
        self.assertIn("no blend-train branch", r.stdout)


class NeverPrinted(unittest.TestCase):
    """(f) P2: no step shows an asset's contents in the public log."""

    # a command word, not part of one (git cat-file -e only tests that a file exists)
    PRINTERS = (r"(?<![\w-])(cat|head|tail|less|more|jq|base64|xxd|od|strings|zcat|zless|gunzip\s+-c"
                r"|python3?\s+-m\s+json\.tool)(?![\w-])")

    def test_no_step_prints_an_asset(self):
        for wf in ALL_WORKFLOWS:
            for job, spec in _jobs(wf).items():
                for s in spec.get("steps", []):
                    for line in _code(str(s.get("run", ""))).splitlines():
                        if not re.search(self.PRINTERS, line):
                            continue
                        for root in _roots() + ["models/", "line_estimate/"]:
                            if root in line:
                                self.fail(f"{wf.name} {job} {_name(s)} prints an asset: {line.strip()}")
                    for line in _code(str(s.get("run", ""))).splitlines():     # git show: to a file, never the log
                        if re.search(r"\bgit\s+show\b", line):
                            self.assertIn(">", line, f"{wf.name} {job}: {line.strip()}")


class OfflineSuites(unittest.TestCase):
    def test_the_asset_suites_run_in_the_gate(self):
        m = re.search(r"^  OFFLINE_TESTS: >-\n((?:    .+\n)+)", BOARD.read_text(), re.M)
        mods = m.group(1).split()
        for suite in ("tests.test_assets", "tests.test_assets_missing", "tests.test_private_assets_ci"):
            self.assertIn(suite, mods)


if __name__ == "__main__":
    unittest.main()
