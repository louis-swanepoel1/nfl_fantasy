"""The ledger push helper and the two ledger pushes' wiring (offline, standard library; git needed).

Owner, 30 Dec 2026: "Record them in the second build (Recommended)"; 29 Dec 2026: "Move the ledger private", "Two
publishes (Recommended)"; 30 Nov 2026: "I am the one paying and the main user". Pre-registered diagnostics
`push_retry` and `token_scope` (reports/registry/others_ledger_20261230.jsonl; reports/others_ledger.md section 2).

push_retry, against a throwaway local bare repo as --remote (one seed: the runs are deterministic):
  (1) a clean run pushes one commit; (2) a competing commit pushed between the checkout and the helper's push ->
  fetch, reset, re-run, push: the competing commit is an ancestor, history linear, our records on top, what the build
  wrote into the folder carried over; (3) no LEDGER_TOKEN -> one ::warning::, exit 0, nothing run, remote unchanged;
  (4) the token never in stdout/stderr, git failing with it in the URL included; (5) every push rejected ->
  ::warning::, exit 0, at most --tries pushes, never a force push or + refspec.
token_scope: the workflow text (problems() on the real files is empty; each deliberate breakage is caught).
"""
import ast
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import ledger_push as LP  # noqa: E402
import test_train_workflow as TW  # noqa: E402  (the YAML-subset reader; its classes are not collected here)

HELPER = ROOT / "scripts" / "ledger_push.py"
BOARD = ROOT / ".github" / "workflows" / "board.yml"
OTHERS = ROOT / ".github" / "workflows" / "others.yml"
SENTINEL = "ghp_SENTINEL0token0value0XYZ"

# A stand-in update command: writes records/<name>.json listing what it saw in the ledger folder, counts its calls in
# a state folder outside the ledger, prints the token (which must come out redacted), and with --compete pushes a
# competing commit from a second clone on its first call only (the other writer landing first).
UPDATE = textwrap.dedent('''
    import json, os, subprocess, sys
    from pathlib import Path
    led, state, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    compete = sys.argv[4] if len(sys.argv) > 4 else ""
    n = int((state / "calls").read_text()) if (state / "calls").exists() else 0
    (state / "calls").write_text(str(n + 1))
    print("update sees token " + os.environ.get("LEDGER_TOKEN", ""))
    if compete and n == 0:
        c = state / "compete"
        subprocess.run(["git", "clone", "-q", "-b", "ledger", compete, str(c)], check=True)
        extra = sys.argv[5] if len(sys.argv) > 5 else ""
        (c / "competing.json").write_text('{"by": "other writer"}')
        if extra:
            (c / extra).write_text("other writer's copy")
        subprocess.run(["git", "-C", str(c), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(c), "commit", "-qm", "competing"], check=True)
        subprocess.run(["git", "-C", str(c), "push", "-q", "origin", "ledger:ledger"], check=True)
    seen = sorted(str(p.relative_to(led)) for p in led.rglob("*") if p.is_file() and ".git" not in p.parts)
    (led / "records").mkdir(exist_ok=True)
    (led / "records" / (name + ".json")).write_text(json.dumps({"saw": seen}))
''')

# pre-receive: log every ref update and whether it is a fast-forward; REJECT_ALL makes it refuse, REJECT_ONCE once.
HOOK = textwrap.dedent('''\
    #!/bin/sh
    while read old new ref; do
      ff=ff
      if [ "$old" != "0000000000000000000000000000000000000000" ]; then
        git merge-base --is-ancestor "$old" "$new" || ff=NOT-FF
      fi
      echo "$ref $ff" >> "$GIT_DIR/push.log"
    done
    [ -e "$GIT_DIR/REJECT_ALL" ] && exit 1
    [ -e "$GIT_DIR/REJECT_ONCE" ] && { rm "$GIT_DIR/REJECT_ONCE"; exit 1; }
    exit 0
''')


def _env(home: Path, token: str | None = SENTINEL) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "LEDGER_TOKEN"}
    env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@x",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@x", PYTHONPATH="")
    if token is not None:
        env["LEDGER_TOKEN"] = token
    return env


class Repo:
    """A bare 'private ledger' with one seed commit on branch ledger, a checkout of it, a state folder."""

    def __init__(self, d: Path):
        self.d, self.bare, self.led, self.state = d, d / "bare.git", d / "ledger", d / "state"
        self.state.mkdir()
        self.env = _env(d)
        self.git("init", "-q", "--bare", "-b", "ledger", str(self.bare))
        self.git("-C", str(self.bare), "config", "receive.denyNonFastForwards", "true")
        hook = self.bare / "hooks" / "pre-receive"
        hook.write_text(HOOK)
        hook.chmod(0o755)
        seed = d / "seed"
        self.git("clone", "-q", str(self.bare), str(seed))
        self.git("-C", str(seed), "checkout", "-q", "-b", "ledger")
        (seed / "README.md").write_text("# Prediction ledger\n")
        self.git("-C", str(seed), "add", "-A")
        self.git("-C", str(seed), "commit", "-qm", "seed")
        self.git("-C", str(seed), "push", "-q", "origin", "ledger:ledger")
        (self.bare / "push.log").unlink()
        self.git("clone", "-q", "-b", "ledger", str(self.bare), str(self.led))
        self.update = d / "update.py"
        self.update.write_text(UPDATE)

    def git(self, *args) -> str:
        return subprocess.run(["git", *args], env=self.env, check=True, capture_output=True, text=True).stdout

    def log(self) -> list[str]:
        return self.git("-C", str(self.bare), "log", "--format=%s", "ledger").split()

    def tree(self) -> set[str]:
        return set(self.git("-C", str(self.bare), "ls-tree", "-r", "--name-only", "ledger").split())

    def show(self, path: str) -> str:
        return self.git("-C", str(self.bare), "show", f"ledger:{path}")

    def pushes(self) -> list[str]:
        p = self.bare / "push.log"
        return p.read_text().splitlines() if p.exists() else []

    def calls(self) -> int:
        p = self.state / "calls"
        return int(p.read_text()) if p.exists() else 0

    def cmd(self, name="ours", compete=False, extra=""):
        c = [sys.executable, str(self.update), str(self.led), str(self.state), name]
        return c + ([str(self.bare)] + ([extra] if extra else []) if compete else [])

    def run(self, update, remote=None, tries=5, token=SENTINEL, ledger_dir=None):
        argv = [sys.executable, str(HELPER), "--dir", str(ledger_dir or self.led), "--message", "Ledger test",
                "--remote", str(remote or self.bare), "--tries", str(tries), "--backoff", "0", "--", *update]
        return subprocess.run(argv, env=_env(self.d, token), capture_output=True, text=True, timeout=120)


class PushRetry(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = Repo(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_1_clean_run_pushes_one_commit(self):
        p = self.r.run(self.r.cmd())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.r.git("-C", str(self.r.bare), "log", "--format=%s", "ledger").splitlines(),
                         ["Ledger test", "seed"])
        self.assertEqual(self.r.pushes(), ["refs/heads/ledger ff"])
        self.assertIn("records/ours.json", self.r.tree())
        self.assertEqual(self.r.calls(), 1)
        self.assertNotIn("::warning::", p.stdout)

    def test_2_competing_push_is_kept_and_ours_reapplied_on_top(self):
        (self.r.led / "trade_values_history.json").write_text('{"weeks": {"2026-17": 1}}')  # the build's own write
        p = self.r.run(self.r.cmd(compete=True))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("push rejected (attempt 1 of 5)", p.stdout)
        self.assertEqual(self.r.calls(), 2)                              # the update re-ran on the new head
        subjects = self.r.git("-C", str(self.r.bare), "log", "--format=%s", "ledger").splitlines()
        self.assertEqual(subjects, ["Ledger test", "competing", "seed"])     # linear, nothing lost
        merges = self.r.git("-C", str(self.r.bare), "rev-list", "--merges", "ledger").split()
        self.assertEqual(merges, [])
        tree = self.r.tree()
        self.assertTrue({"competing.json", "records/ours.json", "trade_values_history.json"} <= tree, tree)
        self.assertIn("competing.json", self.r.show("records/ours.json"))   # re-applied on top of the other's
        self.assertEqual(self.r.show("trade_values_history.json"), '{"weeks": {"2026-17": 1}}')
        self.assertEqual(self.r.pushes(), ["refs/heads/ledger ff", "refs/heads/ledger ff"])  # competitor, then us
        self.assertNotIn("::warning::", p.stdout)

    def test_2b_a_file_the_other_writer_also_changed_keeps_its_copy(self):
        (self.r.led / "adp_2027.json").write_text("our copy")
        p = self.r.run(self.r.cmd(compete=True, extra="adp_2027.json"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.r.show("adp_2027.json"), "other writer's copy")
        self.assertIn("::warning::ledger file adp_2027.json also changed by the other writer", p.stdout)
        self.assertIn("records/ours.json", self.r.tree())

    def test_3_no_token_runs_nothing_and_pushes_nothing(self):
        before = self.r.git("-C", str(self.r.bare), "rev-parse", "ledger")
        for token in (None, ""):
            p = self.r.run(self.r.cmd(), token=token)
            self.assertEqual(p.returncode, 0)
            warns = [l for l in p.stdout.splitlines() if l.startswith("::warning::")]
            self.assertEqual(warns, ["::warning::prediction ledger not recorded (LEDGER_TOKEN secret missing)"])
        self.assertEqual(self.r.calls(), 0)
        self.assertEqual(self.r.git("-C", str(self.r.bare), "rev-parse", "ledger"), before)
        self.assertEqual(self.r.pushes(), [])
        p = self.r.run(self.r.cmd(), ledger_dir=self.r.d / "no-such-ledger")   # no checkout: the same
        self.assertEqual((p.returncode, self.r.calls()), (0, 0))
        self.assertIn("::warning::prediction ledger not recorded (no ledger checkout)", p.stdout)

    def test_4_token_never_printed(self):
        bad = self.r.d / "x-access-token" / SENTINEL / "missing.git"            # git names it in its error
        p = self.r.run(self.r.cmd(), remote=bad, tries=2)
        out = p.stdout + p.stderr
        self.assertEqual(p.returncode, 0)
        self.assertNotIn(SENTINEL, out)
        self.assertIn("***", p.stderr)                  # git's message carried it: redacted, not absent
        self.assertIn("update sees token ***", p.stdout)
        self.assertIn("::warning::prediction ledger not recorded (push rejected 2 times)", p.stdout)
        p = self.r.run(self.r.cmd(), remote=f"https://x-access-token:{SENTINEL}@127.0.0.1:1/r.git", tries=1)
        self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertEqual(LP.redact(f"fatal: https://x-access-token:{SENTINEL}@github.com/a/b.git", SENTINEL),
                         "fatal: https://x-access-token:***@github.com/a/b.git")
        self.assertEqual(LP.redact("https://x-access-token:other@github.com"), "https://x-access-token:***@github.com")

    def test_5_every_push_rejected_warns_and_never_forces(self):
        (self.r.bare / "REJECT_ALL").write_text("")
        LP.RAN.clear()
        old = dict(os.environ)
        try:
            os.environ.clear()
            os.environ.update(_env(self.r.d))
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = LP.main(["--dir", str(self.r.led), "--message", "m", "--remote", str(self.r.bare),
                                "--tries", "3", "--backoff", "0", "--", *self.r.cmd()])
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(code, 0)
        self.assertIn("::warning::prediction ledger not recorded (push rejected 3 times)", out.getvalue())
        pushes = [c for c in LP.RAN if "push" in c]
        self.assertEqual(len(pushes), 3)
        self.assertLessEqual(len(self.r.pushes()), 3)
        for c in pushes:
            self.assertFalse({"--force", "-f", "--force-with-lease", "--mirror"} & set(c), c)
            self.assertFalse([a for a in c if a.startswith("+")], c)
            self.assertEqual(c[-1], "ledger:ledger")
        self.assertTrue(all(l.endswith(" ff") for l in self.r.pushes()), self.r.pushes())
        self.assertEqual(self.r.log(), ["seed"])
        self.assertNotIn(SENTINEL, out.getvalue() + err.getvalue() + repr(LP.RAN))

    def test_5b_failed_fetch_after_a_rejection_pushes_the_same_commit_again(self):
        """A rejected push, then a failed fetch: the next attempt pushes the local commit again (no re-run of the
        update, never 'nothing new to record' with the records unpushed)."""
        (self.r.bare / "REJECT_ONCE").write_text("")
        LP.RAN.clear()
        real, fetches = LP._git, []

        def flaky(args, d, token, show=True):
            if args and args[0] == "fetch":
                fetches.append(args)
                if len(fetches) == 1:
                    return subprocess.CompletedProcess(args, 128, "", "fatal: unable to access remote")
            return real(args, d, token, show)
        old = dict(os.environ)
        try:
            os.environ.clear()
            os.environ.update(_env(self.r.d))
            LP._git = flaky
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = LP.main(["--dir", str(self.r.led), "--message", "Ledger test", "--remote", str(self.r.bare),
                                "--tries", "5", "--backoff", "0", "--", *self.r.cmd()])
        finally:
            LP._git = real
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(code, 0)
        self.assertEqual(len(fetches), 1)
        self.assertIn("ledger: recorded (attempt 2 of 5)", out.getvalue())
        self.assertNotIn("nothing new to record", out.getvalue())
        self.assertNotIn("::warning::", out.getvalue())
        self.assertEqual(self.r.calls(), 1)
        self.assertEqual(self.r.log(), ["Ledger", "test", "seed"])
        self.assertIn("records/ours.json", self.r.tree())
        self.assertTrue(all(l.endswith(" ff") for l in self.r.pushes()), self.r.pushes())

    def test_failed_update_or_nothing_new_pushes_nothing(self):
        p = self.r.run([sys.executable, "-c", "import sys; sys.exit(3)"])
        self.assertEqual(p.returncode, 0)
        self.assertIn("::warning::prediction ledger not recorded (update command exited 3)", p.stdout)
        p = self.r.run([sys.executable, "-c", "pass"])
        self.assertEqual(p.returncode, 0)
        self.assertIn("nothing new to record", p.stdout)
        self.assertEqual((self.r.pushes(), self.r.log()), ([], ["seed"]))

    def test_helper_code_has_no_force_and_no_plus_refspec(self):
        tree = ast.parse(HELPER.read_text())
        doc = ast.get_docstring(tree)
        consts = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                  and n.value != doc]
        self.assertFalse([c for c in consts if "--force" in c or c in ("-f", "--mirror") or c.startswith("+")], consts)
        self.assertNotIn("set -x", HELPER.read_text())


# ---------------------------------------------------------------------------------------------- token_scope
# Where LEDGER_TOKEN may reach (step env or a reusable call's secrets): every other place is a failure.
TOKEN_STEPS = {
    "board.yml": {("gate", "gate"), ("build", "Fetch private assets"), ("build", "Training branch from the private repo"),
                  ("build", "Check out the prediction ledger"), ("build", "Record predictions in the ledger"),
                  ("live-tests", "Fetch private assets"), ("numpy-tests", "Fetch private assets"), ("smoke-breaks", "Fetch private assets"),
                  ("others", "secrets")},
    "others.yml": {("others", "Fetch private assets"), ("others", "Training branch from the private repo"),
                   ("others", "Check out the prediction ledger"), ("others", "Record the other teams' rows in the ledger")},
}
OTHERS_LEDGER = ("Check out the prediction ledger", "Record the other teams' rows in the ledger")
RECORD_IF = "github.event_name != 'pull_request' && github.ref == 'refs/heads/main'"
LEAKS = [r"\bset\s+-x\b", r"\bset\s+-o\s+xtrace\b", r"\bprintenv\b", r"(^\s*|[;&|]\s*)env\s*($|[|>])",
         r"\bexport\s+-p\b", r"\bdeclare\s+-p\b", r"(echo|printf)\b[^\n]*\$\{?LEDGER_TOKEN"]


def _code(text: str) -> str:
    return "\n".join(TW._strip_comment(l) for l in text.splitlines())


def problems(board_text: str, others_text: str) -> list[str]:
    """Every token-scope rule the two workflow texts break (empty = all hold)."""
    out = []
    wfs = {"board.yml": TW.load_yaml(board_text), "others.yml": TW.load_yaml(others_text)}
    texts = {"board.yml": board_text, "others.yml": others_text}
    for name, wf in wfs.items():
        seen = set()
        if "LEDGER_TOKEN" in str(wf.get("env", {})):
            out.append(f"{name}: LEDGER_TOKEN in the workflow env")
        for j, job in wf["jobs"].items():
            if "LEDGER_TOKEN" in str(job.get("env", {})):
                out.append(f"{name}: LEDGER_TOKEN in job {j}'s env")
            if "LEDGER_TOKEN" in str(job.get("secrets", {})):
                seen.add((j, "secrets"))
            for s in job.get("steps", []):
                if "LEDGER_TOKEN" in str(s.get("env", {})):
                    seen.add((j, str(s.get("name") or s.get("id"))))
                if "LEDGER_TOKEN" in str(s.get("with", {})):
                    out.append(f"{name}: LEDGER_TOKEN passed to an action in {j}")
                if s.get("name") == "Assemble site" and "ledger_wide" in str(s.get("run", "")):
                    out.append(f"{name}: a wide ledger file in Assemble site")
        if seen != TOKEN_STEPS[name]:
            out.append(f"{name}: LEDGER_TOKEN reaches {sorted(seen ^ TOKEN_STEPS[name])}")
        code = _code(texts[name])
        for pat in LEAKS:
            if re.search(pat, code, re.M):
                out.append(f"{name}: {pat}")
        for line in re.findall(r"[^\n]*\bpush\b[^\n]*", code):
            if re.search(r"--force|\s-f\b|\+\w|--mirror", line):
                out.append(f"{name}: forced push {line.strip()}")
    oth = wfs["others.yml"]["jobs"]["others"]["steps"]
    names = [s.get("name") for s in oth]
    for n in OTHERS_LEDGER:
        if n not in names:
            out.append(f"others.yml: no step {n!r}")
            continue
        s = oth[names.index(n)]
        if "github.event_name == 'workflow_run'" not in str(s.get("if", "")):
            out.append(f"others.yml: {n!r} not limited to workflow_run")
        if s.get("continue-on-error") not in (True, "true"):
            out.append(f"others.yml: {n!r} not continue-on-error")
        if s.get("id"):
            out.append(f"others.yml: {n!r} has an id a later step could wait on")
    if all(n in names for n in OTHERS_LEDGER) and "Build the other teams' boards" in names:
        b = names.index("Build the other teams' boards")
        if not names.index(OTHERS_LEDGER[0]) < b < names.index(OTHERS_LEDGER[1]):
            out.append("others.yml: checkout, build, record out of order")
        rec = str(oth[names.index(OTHERS_LEDGER[1])].get("run", ""))
        if "scripts/ledger_push.py" not in rec or "scripts/ledger.py update-others data/ledger_wide_others.json ../ledger" not in rec:
            out.append("others.yml: the record step doesn't push through ledger_push.py with update-others")
        if (oth[b].get("env") or {}).get("LEDGER_DIR") != "../ledger":
            out.append("others.yml: the build has no LEDGER_DIR")
    rec = None
    for s in wfs["board.yml"]["jobs"]["build"]["steps"]:
        if s.get("name") == "Record predictions in the ledger":
            rec = s
    if rec is None:
        out.append("board.yml: no record step")
    else:
        if rec.get("if") != RECORD_IF:
            out.append("board.yml: the record step's main-only if changed")
        if rec.get("continue-on-error") not in (True, "true"):
            out.append("board.yml: the record step not continue-on-error")
        run = str(rec.get("run", ""))
        if "scripts/ledger_push.py --dir ../ledger" not in run or \
                "-- python scripts/ledger.py update data/ledger_board.json ../ledger" not in run:
            out.append("board.yml: the record step doesn't push through ledger_push.py")
        if "::warning::prediction ledger not recorded (${LEDGER_UNRECORDED:-no ledger checkout})" not in run:
            out.append("board.yml: the record step's warning changed")
    gate = wfs["board.yml"]["env"]["OFFLINE_TESTS"].split()
    for m in ("tests.test_ledger_others", "tests.test_ledger_push", "tests.test_train_workflow"):
        if m not in gate:
            out.append(f"board.yml: {m} not in the offline gate")
    return out


class TokenScope(unittest.TestCase):
    def setUp(self):
        self.board, self.others = BOARD.read_text(), OTHERS.read_text()

    def test_the_workflows_hold_every_rule(self):
        self.assertEqual(problems(self.board, self.others), [])

    def _breaks(self, board=None, others=None):
        got = problems(board if board is not None else self.board, others if others is not None else self.others)
        self.assertTrue(set(got) - set(problems(self.board, self.others)), "a deliberate breakage passed")
        return got

    def _sub(self, text, old, new, count=1):
        self.assertIn(old, text)
        return text.replace(old, new, count)

    def test_each_deliberate_breakage_fails(self):
        o, b = self.others, self.board
        wr = "        if: github.event_name == 'workflow_run' && steps.data.outputs.cache-hit == 'true'\n"
        self.assertEqual(o.count(wr), 2)
        # dropping the workflow_run condition from either ledger step (it would run on a pull request)
        self._breaks(others=self._sub(o, wr, "        if: steps.data.outputs.cache-hit == 'true'\n"))
        i = o.index(wr) + 1
        self._breaks(others=o[:i] + o[i:].replace(wr, "        if: steps.data.outputs.cache-hit == 'true'\n", 1))
        # continue-on-error dropped from the record step
        rec = o.index("Record the other teams' rows in the ledger")
        self._breaks(others=o[:rec] + o[rec:].replace("        continue-on-error: true\n", "", 1))
        # the token printed, traced or dumped
        for leak in ('echo "$LEDGER_TOKEN"', "set -x", "printenv", "env | sort", 'printf %s "${LEDGER_TOKEN}"'):
            self._breaks(others=self._sub(o, "          [ -n \"$LEDGER_TOKEN\" ] || skip",
                                          f"          {leak}\n          [ -n \"$LEDGER_TOKEN\" ] || skip"))
        # a forced push
        for push in ("git push --force origin ledger", "git push -f x ledger", "git push x +ledger:ledger"):
            self._breaks(board=self._sub(b, "          python3 scripts/ledger_push.py", f"          {push}\n"
                                         "          python3 scripts/ledger_push.py"))
        # the token in a job env or a new step
        self._breaks(others=self._sub(o, '      FAST_BUILD: "1"\n',
                                      '      FAST_BUILD: "1"\n      LEDGER_TOKEN: ${{ secrets.LEDGER_TOKEN }}\n'))
        self._breaks(others=self._sub(o, '          OTHER_TEAMS_BUDGET: "600"\n',
                                      '          OTHER_TEAMS_BUDGET: "600"\n          LEDGER_TOKEN: ${{ secrets.LEDGER_TOKEN }}\n'))
        # the wide file copied into the site
        self._breaks(others=self._sub(o, "          if [ -f data/teams.json ]; then cp data/teams.json _site/data/; fi\n",
                                      "          cp data/ledger_wide_others.json _site/data/\n"))
        # board.yml's record step: main-only if, the helper, the gate list
        self._breaks(board=self._sub(b, f"        if: {RECORD_IF}\n", "        if: github.ref == 'refs/heads/main'\n"))
        self._breaks(board=self._sub(b, "python3 scripts/ledger_push.py --dir ../ledger", "python3 scripts/x.py --dir ../ledger"))
        self._breaks(board=self._sub(b, " tests.test_ledger_push\n", "\n"))
        self._breaks(board=self._sub(b, " tests.test_ledger_others", ""))
        # the record step moved before the build, or given an id the deploy could wait on
        self._breaks(others=self._sub(o, "      - name: Record the other teams' rows in the ledger\n",
                                      "      - name: Record the other teams' rows in the ledger\n        id: rec\n"))

    def test_others_assemble_site_never_copies_the_wide_file(self):
        _, step = TW.step_named(TW.load_yaml(self.others), "others", "Assemble site")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            repo, site = d / "repo", d / "owner-site"
            (repo / "data" / "boards").mkdir(parents=True)
            (site / "data").mkdir(parents=True)
            (site / "data" / "board.json").write_text("{}")
            (site / "data" / "teams.json").write_text('{"owner_roster_id": 11}')
            subprocess.run(["tar", "-cf", str(site / "artifact.tar"), "-C", str(site), "data"], check=True)
            for f in ("boards/1.json", "boards/11.json", "teams.json", "ledger_wide_others.json",
                      "ledger_wide.json", "ledger_board.json", "board.json"):
                (repo / "data" / f).write_text('{"owner_roster_id": 11}')
            r = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=repo, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            got = sorted(str(p.relative_to(repo / "_site")) for p in (repo / "_site").rglob("*") if p.is_file())
        self.assertEqual(got, ["data/board.json", "data/boards/1.json", "data/teams.json"])

    def _checkout(self, token: str, heads: str):
        """Run others.yml's checkout step with a logging fake git: (exit, git calls, stdout, ../ledger made?)."""
        _, step = TW.step_named(TW.load_yaml(self.others), "others", "Check out the prediction ledger")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "repo").mkdir()
            (d / "bin").mkdir()
            log = d / "git.log"
            fake = d / "bin" / "git"
            fake.write_text(f'#!/bin/sh\necho "$@" >> "{log}"\n'
                            f'case "$*" in *ls-remote*) printf "{heads}";; esac\n'
                            'case "$*" in *"worktree add"*) mkdir -p ../ledger;; esac\nexit 0\n')
            fake.chmod(0o755)
            env = {"PATH": f"{d / 'bin'}:{os.environ.get('PATH', '/usr/bin:/bin')}", "HOME": str(d),
                   "LEDGER_REPO": "louis-swanepoel1/nfl_fantasy_ledger", "LEDGER_TOKEN": token,
                   "GITHUB_ENV": str(d / "github_env")}
            r = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=d / "repo", env=env, capture_output=True,
                               text=True, timeout=60)
            calls = log.read_text().splitlines() if log.exists() else []
            return r.returncode, calls, r.stdout + r.stderr, (d / "ledger").exists(), (d / "github_env").exists()

    def test_others_checkout_step(self):
        code, calls, out, made, genv = self._checkout("", "")
        self.assertEqual((code, made, genv), (0, False, False))    # no LEDGER_UNRECORDED on the others' pages
        self.assertFalse([c for c in calls if re.search(r"\b(fetch|ls-remote|push|worktree)\b", c)], calls)
        self.assertIn("::warning::LEDGER_TOKEN secret missing: the other teams' rows are not recorded", out)
        code, calls, out, made, _ = self._checkout(SENTINEL, "")         # no ledger branch yet: never starts one
        self.assertEqual((code, made), (0, False))
        self.assertIn("no ledger branch yet", out)
        self.assertFalse([c for c in calls if "orphan" in c or "worktree" in c], calls)
        code, calls, out, made, _ = self._checkout(SENTINEL, "abc refs/heads/ledger")
        self.assertEqual((code, made), (0, True))
        self.assertNotIn(SENTINEL, out)
        for c in [c for c in calls if re.search(r"\b(fetch|ls-remote)\b", c)]:
            self.assertIn(f"https://x-access-token:{SENTINEL}@github.com/louis-swanepoel1/nfl_fantasy_ledger.git", c)
            self.assertIn("http.https://github.com/.extraheader=", c)

    def test_a_pull_request_never_reaches_the_ledger_steps(self):
        # On a pull request board.yml calls others.yml (workflow_call): github.event_name is the caller's,
        # 'pull_request', so each ledger step's `github.event_name == 'workflow_run' && ...` is false.
        wf = TW.load_yaml(self.others)
        steps = {s.get("name"): s for s in wf["jobs"]["others"]["steps"]}
        for n in OTHERS_LEDGER:
            cond = steps[n]["if"]
            self.assertTrue(cond.startswith("github.event_name == 'workflow_run' && "), cond)
            self.assertNotIn("||", cond)
        call = TW.load_yaml(self.board)["jobs"]["others"]
        self.assertIn("github.event_name == 'pull_request'", call["if"])
        self.assertEqual(wf["permissions"]["contents"], "read")        # nothing pushes to this public repo


if __name__ == "__main__":
    unittest.main()
