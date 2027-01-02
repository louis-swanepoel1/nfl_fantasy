"""scripts/assets.py: the private assets' manifest and fetch/push/check, on a local bare repo (offline, no numpy).

Owner, 29 Dec 2026: "move what we want to keep private/proprietary to the private repository as long as it does not
hinder the board builds or go's over action minutes" ("Models, settings, ranks (Recommended)"); registry
reports/registry/private_assets.jsonl bars P3 (fetch/push/check, token never printed) and P6 (fit tools say
'run scripts/assets.py push'). Skips with a reason when no git binary is on the path.
"""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import assets as A  # noqa: E402

GIT = shutil.which("git")
TOKEN = "secret-xyz-0123456789"

# The fixed MOVE list (owner's option card, 29 Dec 2026): dropping any of these from MANIFEST fails here.
FIXED_MOVE = (
    "data/models/blend_RB/export.json", "data/models/blend_TE/champ.json", "data/models/blend_WR/L2.json",
    "data/keepers_carry_params.json", "data/keepers_params.json", "data/line_estimate_params.json",
    "data/qb_upgrade_params.json", "data/range_params.json", "data/returns_params.json", "data/sim_params.json",
    "data/sim_params_tuned.json", "data/training/ecr_hist.json.gz", "data/training/dyn_ranks.json.gz",
)
# Candidates the inventory moved (reports/private_assets.md).
CANDIDATES_MOVED = ("data/play_calib.json", "data/play_calib_qbk.json", "data/plays_hurt.json",
                    "data/next_week_band.json", "data/range_spread.json", "data/script_adj.json")
# Stay public: switches, guards, config-like and training rows.
STAY = ("data/blend_switch.json", "data/own_switch.json", "data/next_week_switch.json", "data/sim_tune_switch.json",
        "data/range_spread_switch.json", "data/line_estimate_switch.json", "data/healthy_switch.json",
        "data/season_guard.json", "data/fit_seasons.json", "data/experiments.json", "data/league_backtest.json",
        "data/trade_values_history.json", "data/weather/game_wx.json", "data/training/rows_2025.json.gz",
        "data/training/player_effect.json.gz", "data/training/rain_hist.json.gz", "data/training/repack.json",
        "data/board.json", "index.html", "data/models", "data/modelsX/a.json")

# P6: each fit tool that writes a MANIFEST file prints the push reminder through assets.note_written.
FIT_TOOLS = ("scripts/sim_fit.py", "scripts/research_ranges.py", "scripts/returns_fit.py", "scripts/qb_upgrade_fit.py",
             "scripts/keepers_fit.py", "scripts/dev/lineest/export.py", "scripts/dev/train_weekly.py",
             "scripts/fit_script_adj.py", "scripts/dev/pcalib/params.py", "scripts/dev/qbkcalib/run.py",
             "scripts/dev/playshurt/params.py", "scripts/dev/futurenext/next_band.py",
             "scripts/dev/carrygames/carry_score.py", "scripts/dev/keyrole/write_lam.py")


def _run_git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def _fake_assets(base: Path) -> list[str]:
    """Every EXPECTED file plus one model file per expected folder, with small fake contents."""
    rels = list(A.EXPECTED) + [d + "/export.json" for d in A.EXPECTED_DIRS]
    for r in rels:
        p = base / r
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('{"fake": "%s"}\n' % r)
    return sorted(rels)


def _cli(*args, env=None):
    """scripts/assets.py as the build runs it: (exit code, stdout + stderr)."""
    e = dict(os.environ)
    for k in ("LEDGER_TOKEN", "ASSETS_URL", "ASSETS_REPO", "GITHUB_ACTIONS"):
        e.pop(k, None)
    e.update(env or {})
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "assets.py"), *args], capture_output=True, text=True,
                       env=e, timeout=300)
    return p.returncode, p.stdout + p.stderr


class Manifest(unittest.TestCase):
    def test_fixed_move_and_candidates_covered(self):
        for rel in FIXED_MOVE + CANDIDATES_MOVED:
            self.assertTrue(A.allowed(rel), rel)

    def test_public_files_not_in_manifest(self):
        for rel in STAY:
            self.assertFalse(A.allowed(rel), rel)

    def test_traversal_and_odd_paths_refused(self):
        for rel in ("../data/range_params.json", "/data/range_params.json", "data/../data/range_params.json",
                    "data/models/../../etc/passwd", "data//range_params.json", "data/models/./x.json",
                    "data\\range_params.json", "", "data/range_params.json/"):
            self.assertFalse(A.allowed(rel), rel)

    def test_expected_is_the_fixed_list(self):
        for rel in FIXED_MOVE:
            if not rel.startswith("data/models/"):
                self.assertIn(rel, A.EXPECTED)
        self.assertEqual(set(A.EXPECTED_DIRS), {f"data/models/blend_{p}" for p in ("RB", "TE", "WR")})

    def test_copy_in_refuses_non_manifest_and_links(self):
        with tempfile.TemporaryDirectory() as s, tempfile.TemporaryDirectory() as r:
            src, root = Path(s), Path(r)
            (src / "data").mkdir()
            (src / "data" / "range_params.json").write_text("{}")
            (src / "data" / "blend_switch.json").write_text('{"RB": false}')       # public file: never written
            (src / "README.md").write_text("x")
            outside = Path(tempfile.mkdtemp())
            self.addCleanup(shutil.rmtree, outside, True)
            (root / "data").mkdir()
            os.symlink(outside, root / "data" / "models")                            # a link on the way out
            (src / "data" / "models" / "blend_RB").mkdir(parents=True)
            (src / "data" / "models" / "blend_RB" / "export.json").write_text("{}")
            copied, refused = A.copy_in(src, root)
            self.assertEqual(copied, ["data/range_params.json"])
            self.assertIn("data/blend_switch.json", refused)
            self.assertIn("data/models/blend_RB/export.json", refused)
            self.assertFalse((root / "data" / "blend_switch.json").exists())
            self.assertEqual(list(outside.iterdir()), [])

    def test_missing_reason_and_present(self):
        self.assertEqual(A.missing_reason("data/range_params.json"),
                         "range_params.json missing: private assets not fetched (scripts/assets.py fetch)")
        with tempfile.TemporaryDirectory() as r:
            self.assertFalse(A.present(r))
            _fake_assets(Path(r))
            self.assertTrue(A.present(r), A.missing(r))
            shutil.rmtree(Path(r) / "data" / "models" / "blend_TE")
            Path(r, "data", "models", "blend_TE").mkdir()                            # empty counts as missing
            self.assertEqual(A.missing(r), ["data/models/blend_TE/"])


class NoteWritten(unittest.TestCase):
    def test_prints_for_manifest_paths_only(self):
        """Its own temp tree (re-check fix round, 2 Jan 2027): the real data/models is a private asset, absent on a
        checkout that didn't fetch, and this suite runs in the deploy gate before the build's fallback."""
        with tempfile.TemporaryDirectory() as r:
            root = Path(r).resolve() / "repo"
            (root / "data" / "models").mkdir(parents=True)
            (root / "data" / "range_params.json").write_text("{}\n")
            with mock.patch.object(A, "ROOT", root):
                self._check(root)

    def _check(self, root):
        for path, want in ((root / "data" / "range_params.json", True), (root / "data" / "models", True),
                           (root / "data" / "blend_switch.json", False), (Path("/tmp/x/range_params.json"), False)):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                A.note_written(path)
            if want:
                self.assertIn("run scripts/assets.py push to keep it", buf.getvalue(), path)
            else:
                self.assertEqual(buf.getvalue(), "", path)

    def test_fit_tools_call_it(self):
        for rel in FIT_TOOLS:
            self.assertTrue("note_written(" in (ROOT / rel).read_text(), rel)


@unittest.skipUnless(GIT, "no git binary on the path: assets fetch/push need git")
class BareRepo(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="test_assets_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bare = self.tmp / "private.git"
        _run_git("init", "-q", "--bare", str(self.bare), cwd=self.tmp)
        seed = self.tmp / "seed"
        seed.mkdir()
        _run_git("init", "-q", cwd=seed)
        _run_git("checkout", "-q", "-b", "assets", cwd=seed)
        self.rels = _fake_assets(seed)
        (seed / "data" / "blend_switch.json").write_text('{"RB": false}\n')     # not in MANIFEST: never fetched
        (seed / "notes.txt").write_text("private notes\n")
        _run_git("add", "-A", cwd=seed)
        _run_git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "seed", cwd=seed)
        _run_git("push", "-q", str(self.bare), "assets", cwd=seed)
        self.env = {"ASSETS_URL": str(self.bare)}
        self.root = self.tmp / "root"
        self.root.mkdir()

    def _commits(self):
        p = subprocess.run(["git", "rev-list", "--count", "assets"], cwd=self.bare, capture_output=True, text=True)
        return int(p.stdout.strip())

    def _show(self, rel):
        return subprocess.run(["git", "show", f"assets:{rel}"], cwd=self.bare, capture_output=True,
                              text=True).stdout

    def test_fetch_only_manifest_then_check(self):
        rc, out = _cli("fetch", "--root", str(self.root), env=self.env)
        self.assertEqual(rc, 0, out)
        self.assertEqual(A.files(self.root), self.rels)
        self.assertFalse((self.root / "data" / "blend_switch.json").exists())
        self.assertFalse((self.root / "notes.txt").exists())
        self.assertRegex(out, r"assets: fetched %d files, [0-9.]+ MB, [0-9.]+ s" % len(self.rels))
        self.assertEqual(_cli("check", "--root", str(self.root))[0], 0)
        (self.root / "data" / "sim_params.json").unlink()
        rc, out = _cli("check", "--root", str(self.root))
        self.assertEqual(rc, 1)
        self.assertIn("data/sim_params.json missing", out)

    def test_check_reads_the_fetched_tree(self):
        _cli("fetch", "--root", str(self.root), env=self.env)
        extra = "data/models/blend_RB/export.json"
        (self.root / extra).unlink()
        rc, out = _cli("check", "--root", str(self.root))
        self.assertEqual(rc, 1)
        self.assertIn(extra, out)

    def test_push_only_changes(self):
        _cli("fetch", "--root", str(self.root), env=self.env)
        n0 = self._commits()
        rc, out = _cli("push", "--root", str(self.root), env=self.env)
        self.assertEqual((rc, self._commits()), (0, n0), out)
        self.assertIn("unchanged", out)
        (self.root / "data" / "range_params.json").write_text('{"refit": 1}\n')
        rc, out = _cli("push", "--root", str(self.root), "-m", "refit ranges", env=self.env)
        self.assertEqual((rc, self._commits()), (0, n0 + 1), out)
        self.assertIn("data/range_params.json", out)
        self.assertNotIn("refit\": 1", out)                                         # names only, never contents
        diff = subprocess.run(["git", "diff", "--name-only", "assets~1", "assets"], cwd=self.bare,
                              capture_output=True, text=True).stdout.split()
        self.assertEqual(diff, ["data/range_params.json"])
        self.assertEqual(self._show("notes.txt"), "private notes\n")                 # nothing on the branch is lost

    def test_push_starts_the_branch(self):
        bare2 = self.tmp / "empty.git"
        _run_git("init", "-q", "--bare", str(bare2), cwd=self.tmp)
        _fake_assets(self.root)
        (self.root / "data" / "blend_switch.json").write_text("{}")
        rc, out = _cli("push", "--root", str(self.root), env={"ASSETS_URL": str(bare2)})
        self.assertEqual(rc, 0, out)
        tree = subprocess.run(["git", "ls-tree", "-r", "--name-only", "assets"], cwd=bare2, capture_output=True,
                              text=True).stdout.split()
        self.assertEqual(sorted(tree), self.rels)

    def test_unreachable_is_soft_unless_strict(self):
        env = {"ASSETS_URL": str(self.tmp / "nowhere.git"), "LEDGER_TOKEN": TOKEN}
        rc, out = _cli("fetch", "--root", str(self.root), env=env)
        self.assertEqual(rc, 0, out)
        self.assertIn("::warning::assets not fetched (repo unreachable)", out)
        rc, out = _cli("fetch", "--root", str(self.root), "--strict", env=env)
        self.assertEqual(rc, 1, out)
        self.assertNotIn(TOKEN, out)
        self.assertEqual(A.files(self.root), [])

    def test_no_branch_and_ci_without_token(self):
        bare2 = self.tmp / "empty.git"
        _run_git("init", "-q", "--bare", str(bare2), cwd=self.tmp)
        rc, out = _cli("fetch", "--root", str(self.root), env={"ASSETS_URL": str(bare2)})
        self.assertEqual(rc, 0)
        self.assertIn("(no assets branch)", out)
        rc, out = _cli("fetch", "--root", str(self.root), env={"GITHUB_ACTIONS": "true"})
        self.assertEqual(rc, 0)
        self.assertIn("::warning::assets not fetched (LEDGER_TOKEN secret missing)", out)

    def test_token_never_printed(self):
        # The real token URL form, sent through a proxy that refuses at once (no network needed): every line
        # printed by fetch and push is free of the token, on failure too.
        env = {"LEDGER_TOKEN": TOKEN, "ASSETS_REPO": "nobody/none", "HTTPS_PROXY": "", "https_proxy": "",
               "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "http.proxy", "GIT_CONFIG_VALUE_0": "http://127.0.0.1:9"}
        for args in (("fetch", "--root", str(self.root)), ("fetch", "--strict", "--root", str(self.root))):
            rc, out = _cli(*args, env=env)
            self.assertNotIn(TOKEN, out)
            self.assertNotIn("x-access-token", out)
            self.assertIn("::warning::assets not fetched", out)
        _fake_assets(self.root)
        rc, out = _cli("push", "--root", str(self.root), env=env)
        self.assertEqual(rc, 1)
        self.assertNotIn(TOKEN, out)

    def test_redact(self):
        with mock.patch.dict(os.environ, {"LEDGER_TOKEN": TOKEN, "ASSETS_REPO": "o/r"}, clear=False):
            os.environ.pop("ASSETS_URL", None)
            url, opts, secrets = A._remote()
        self.assertIn(TOKEN, url)
        self.assertEqual(opts, ["-c", "http.https://github.com/.extraheader="])
        msg = f"fatal: unable to access '{url}': could not resolve host; token {TOKEN}"
        red = A._redact(msg, secrets)
        self.assertNotIn(TOKEN, red)
        self.assertNotIn("x-access-token", red)
        # Every git line goes through the redaction: git itself echoing the secret is scrubbed.
        with mock.patch.dict(os.environ, {"GIT_AUTHOR_NAME": TOKEN, "GIT_AUTHOR_EMAIL": "a@b"}):
            rc, out = A._git(["var", "GIT_AUTHOR_IDENT"], ROOT, secrets)
        self.assertEqual(rc, 0, out)
        self.assertNotIn(TOKEN, out)
        self.assertIn("<remote>", out)


if __name__ == "__main__":
    unittest.main()
