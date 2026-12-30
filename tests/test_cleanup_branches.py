"""The one-off branch cleanup (.github/workflows/cleanup_branches.yml; owner, 29 Dec 2026: "Let's do this").

Runs the workflow's own shell step against a throwaway origin: it may delete only claude/ branches fully in main
with no open pull request, and nothing at all on a dry run. Standard library + git; no network (gh is faked).
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "cleanup_branches.yml"


def step_script() -> str:
    """The `run: |` block of the workflow's delete step, dedented."""
    text = WORKFLOW.read_text()
    m = re.search(r"- name: Delete claude/ branches fully in main\n(?:.*\n)*?\s+run: \|\n((?:\s{10}.*\n|\n)+)", text)
    assert m, "delete step not found"
    return "\n".join(line[10:] for line in m.group(1).splitlines()) + "\n"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


class Cleanup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.origin = t / "origin.git"
        git(t, "init", "-q", "--bare", "-b", "main", str(self.origin))
        seed = t / "seed"
        git(t, "clone", "-q", str(self.origin), str(seed))
        env = ["-c", "user.name=t", "-c", "user.email=t@t"]
        def commit(msg):
            (seed / "f.txt").write_text(msg)
            git(seed, "add", "f.txt")
            git(seed, *env, "commit", "-q", "-m", msg)
        commit("base")
        git(seed, "push", "-q", "origin", "HEAD:main")
        for b in ("claude/merged", "claude/open-pr", "other/merged", "blend-train"):
            git(seed, "push", "-q", "origin", f"HEAD:refs/heads/{b}")
        commit("work not in main")
        git(seed, "push", "-q", "origin", "HEAD:refs/heads/claude/unmerged")
        self.work = t / "work"
        git(t, "clone", "-q", str(self.origin), str(self.work))
        fake = t / "bin"
        fake.mkdir()
        (fake / "gh").write_text("#!/bin/sh\necho claude/open-pr\n")
        (fake / "gh").chmod(0o755)
        self.env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}", "GITHUB_REPOSITORY": "o/r"}

    def tearDown(self):
        self.tmp.cleanup()

    def run_step(self, dry: bool) -> str:
        r = subprocess.run(["bash", "-c", step_script()], cwd=self.work, capture_output=True, text=True,
                           env={**self.env, "DRY_RUN": "true" if dry else "false"})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def heads(self) -> set:
        out = git(self.origin, "for-each-ref", "--format=%(refname:strip=2)", "refs/heads")
        return set(out.split())

    def test_deletes_only_merged_claude_branches_without_an_open_pr(self):
        out = self.run_step(dry=False)
        self.assertEqual(self.heads(), {"main", "blend-train", "other/merged", "claude/open-pr", "claude/unmerged"})
        self.assertIn("deleted claude/merged", out)
        self.assertIn("keep   claude/open-pr", out)
        self.assertIn("keep   claude/unmerged", out)

    def test_dry_run_deletes_nothing(self):
        out = self.run_step(dry=True)
        self.assertIn("would delete claude/merged", out)
        self.assertEqual(self.heads(), {"main", "blend-train", "other/merged", "claude/merged", "claude/open-pr",
                                        "claude/unmerged"})

    def test_started_by_hand_only(self):
        text = WORKFLOW.read_text()
        on = text.split("\non:", 1)[1].split("\npermissions:", 1)[0]
        self.assertIn("workflow_dispatch:", on)
        for trigger in ("push:", "schedule:", "pull_request:"):
            self.assertNotIn(trigger, on)


if __name__ == "__main__":
    unittest.main()
