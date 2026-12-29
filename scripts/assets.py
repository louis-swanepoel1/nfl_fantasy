#!/usr/bin/env python3
"""Private assets: the fitted models, fitted settings files and expert/dynasty rank history, kept on the private
repo's `assets` branch, never in this public repo (owner, 29 Dec 2026: "move what we want to keep
private/proprietary to the private repository as long as it does not hinder the board builds or go's over action
minutes"; option card the same day: "Models, settings, ranks (Recommended)"; reports/private_assets.md).

    python scripts/assets.py fetch [--root .] [--strict]   # the `assets` branch's MANIFEST files into place
    python scripts/assets.py push  [--root .] [-m MSG]     # this tree's MANIFEST files onto the `assets` branch
    python scripts/assets.py check [--root .]              # exit 1 naming each expected file that is missing

MANIFEST below is the one list everything reads (loaders, .gitignore checks, workflows, tests). The branch holds the
files at their repo paths. Fetch copies only MANIFEST paths into place (never anything else, never a path with '..'
or a link) and never deletes a local file; push copies this tree's MANIFEST files over the branch, commits only if
something changed and never deletes a file on the branch.

Where: the private ledger repo (LEDGER_REPO, louis-swanepoel1/nfl_fantasy_ledger; ASSETS_REPO overrides; ASSETS_URL
overrides the whole URL, e.g. a local bare repo for tests). In CI the LEDGER_TOKEN secret rides in the URL exactly as
board.yml's ledger step does, with checkout's extraheader cleared for that command; locally the session's own git
credentials. The URL and token are never printed: git's output is redacted before any line of it is shown.

Failure: no token in CI, the repo unreachable or no `assets` branch -> '::warning::assets not fetched (<reason>)' and
exit 0, so the build still runs (the Blend falls back to own_model with its warning; a missing params file is named at
the top of the page). --strict exits 1 instead. There is never a fallback to a public copy.

Standard library and the git binary only (no numpy).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent

# The one list: path patterns relative to the repo root. "dir/**" is every file under dir; other entries are exact
# paths (fnmatch patterns allowed, never across "/"). Every path here is private: not tracked, git-ignored, never in
# the deployed site or an uploaded artifact (reports/private_assets.md has the inventory and each file's writer).
MANIFEST = (
    "data/models/**",                       # blend exports (train_blend.py current, train_weekly.py)
    "data/keepers_carry_params.json",       # scripts/dev/carrygames/carry_score.py params
    "data/keepers_params.json",             # keepers_fit.py
    "data/line_estimate_params.json",       # scripts/dev/lineest/export.py, train_weekly.py line-params
    "data/qb_upgrade_params.json",          # qb_upgrade_fit.py
    "data/range_params.json",               # research_ranges.py params
    "data/returns_params.json",             # returns_fit.py params / hurt-served, scripts/dev/keyrole/write_lam.py
    "data/sim_params.json",                 # sim_fit.py params
    "data/sim_params_tuned.json",           # sim_tune.py (derived settings; the file holds its output)
    "data/training/ecr_hist.json.gz",       # ecr_hist.py pack (FantasyPros weekly rank history)
    "data/training/dyn_ranks.json.gz",      # keepers_fit.py (dynasty rank history)
    # Candidates the inventory moved (a fit/research tool writes each and it holds fitted numbers):
    "data/play_calib.json",                 # scripts/dev/pcalib/params.py
    "data/play_calib_qbk.json",             # scripts/dev/qbkcalib/run.py --params
    "data/plays_hurt.json",                 # scripts/dev/playshurt/params.py
    "data/next_week_band.json",             # scripts/dev/futurenext/next_band.py
    "data/range_spread.json",               # card_range_tune.py (derived spreads; the file holds its output)
    "data/script_adj.json",                 # fit_script_adj.py
)

# Must-have files: a build without any of these is missing private assets (check, present, missing).
EXPECTED = tuple(p for p in MANIFEST if "*" not in p)
EXPECTED_DIRS = ("data/models/blend_RB", "data/models/blend_TE", "data/models/blend_WR")   # each non-empty

BRANCH = "assets"
DEFAULT_REPO = "louis-swanepoel1/nfl_fantasy_ledger"
TREE_RECORD = Path(".cache") / "assets_tree.json"     # what the last fetch found on the branch (names only)
GIT_TIMEOUT = 180
FETCH_HINT = "private assets not fetched (scripts/assets.py fetch)"


# ---------------------------------------------------------------------------------------------- the manifest

def allowed(rel: str) -> bool:
    """True when rel (a repo-relative POSIX path) is a MANIFEST path and a safe one: not absolute, no '..', no
    empty or '.' parts, no backslash."""
    if not rel or "\\" in rel or rel.startswith("/"):
        return False
    parts = PurePosixPath(rel).parts
    if any(p in ("..", ".", "") for p in parts) or rel != "/".join(parts):
        return False
    for pat in MANIFEST:
        if pat.endswith("/**"):
            if rel.startswith(pat[:-2]) and len(rel) > len(pat) - 2:
                return True
        elif "/".join(PurePosixPath(pat).parts[:-1]) == "/".join(parts[:-1]) and fnmatch.fnmatchcase(rel, pat):
            return True
    return False


def _walk(base: Path) -> list[str]:
    """Every regular file under base as a sorted POSIX path relative to base (links and .git skipped)."""
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d != ".git" and not os.path.islink(os.path.join(dirpath, d))]
        for f in filenames:
            p = Path(dirpath) / f
            if p.is_symlink() or not p.is_file():
                continue
            out.append(p.relative_to(base).as_posix())
    return sorted(out)


def files(root: Path | str = ROOT) -> list[str]:
    """Sorted repo-relative paths of the MANIFEST files that exist under root."""
    root = Path(root)
    found = set()
    for pat in MANIFEST:
        if pat.endswith("/**"):
            d = root / pat[:-3]
            if d.is_dir():
                found.update(pat[:-3] + "/" + r for r in _walk(d))
        else:
            parent = root / PurePosixPath(pat).parent
            if parent.is_dir():
                for p in parent.glob(PurePosixPath(pat).name):
                    if p.is_file() and not p.is_symlink():
                        found.add(p.relative_to(root).as_posix())
    return sorted(r for r in found if allowed(r))


def _recorded(root: Path) -> list[str]:
    try:
        rec = json.loads((root / TREE_RECORD).read_text())
        return [p for p in rec.get("paths", []) if allowed(p)]
    except (OSError, ValueError, AttributeError):
        return []


def missing(root: Path | str = ROOT) -> list[str]:
    """Expected but absent: EXPECTED, each EXPECTED_DIRS folder (empty counts as absent) and every path the last
    fetch found on the branch (when known)."""
    root = Path(root)
    out = [p for p in EXPECTED if not (root / p).is_file()]
    out += [d + "/" for d in EXPECTED_DIRS if not (root / d).is_dir() or not _walk(root / d)]
    out += [p for p in _recorded(root) if p not in EXPECTED and not (root / p).is_file()]
    return sorted(set(out))


def present(root: Path | str = ROOT) -> bool:
    """True when every expected private asset is in place."""
    return not missing(root)


def missing_reason(path) -> str:
    """The warning for a missing asset, e.g. 'range_params.json missing: private assets not fetched (...)'."""
    name = Path(str(path)).name or str(path)
    return f"{name} missing: {FETCH_HINT}"


def note_written(path) -> None:
    """Fit tools call this after writing a file: a MANIFEST path under the repo gets one line reminding to push it
    (the file is private, so git no longer carries it). Anything else prints nothing."""
    try:
        rel = Path(path).resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return
    if allowed(rel) or (Path(path).is_dir() and allowed(rel + "/x")):
        print(f"wrote {rel}: run scripts/assets.py push to keep it")


# ---------------------------------------------------------------------------------------------- git plumbing

def _remote() -> tuple[str, list[str], list[str]]:
    """(url, git -c options, secrets to redact). Never printed."""
    url = os.environ.get("ASSETS_URL", "").strip()
    token = os.environ.get("LEDGER_TOKEN", "").strip()
    secrets = [s for s in (token, url) if s]
    if url:
        return url, [], secrets
    repo = os.environ.get("ASSETS_REPO", "").strip() or os.environ.get("LEDGER_REPO", "").strip() or DEFAULT_REPO
    if token:
        url = f"https://x-access-token:{token}@github.com/{repo}.git"
        return url, ["-c", "http.https://github.com/.extraheader="], secrets + [url]
    return f"https://github.com/{repo}.git", [], secrets


def _redact(text: str, secrets: list[str]) -> str:
    for s in sorted(secrets, key=len, reverse=True):
        if s:
            text = text.replace(s, "<remote>")
    if "x-access-token:" in text:           # belt and braces: anything token-shaped left over
        text = "\n".join("<redacted>" if "x-access-token:" in ln else ln for ln in text.splitlines())
    return text


def _git(args: list[str], cwd: Path, secrets: list[str], ok=(0,), stdin: str | None = None) -> tuple[int, str]:
    """Run git quietly: (exit code, redacted stdout+stderr). No prompts, a timeout, never raises."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=GIT_TIMEOUT,
                           env=env, input=stdin)
    except subprocess.TimeoutExpired:
        return 124, f"git timed out after {GIT_TIMEOUT}s"
    except OSError as e:
        return 127, f"git could not start ({e.__class__.__name__})"
    return p.returncode, _redact((p.stdout or "") + (p.stderr or ""), secrets)


def _first_line(text: str) -> str:
    for ln in text.splitlines():
        ln = ln.strip()
        if ln:
            return ln[:160]
    return "no output"


def _fetch_branch(tmp: Path, url: str, opts: list[str], secrets: list[str]) -> tuple[bool, str]:
    """git init + shallow fetch of BRANCH into tmp, checked out. (ok, reason when not)."""
    _git(["init", "-q"], tmp, secrets)
    rc, out = _git(opts + ["fetch", "-q", "--depth", "1", url, f"refs/heads/{BRANCH}"], tmp, secrets)
    if rc != 0:
        rc2, heads = _git(opts + ["ls-remote", "--heads", url, BRANCH], tmp, secrets)
        if rc2 != 0:
            return False, "repo unreachable"
        if not heads.strip():
            return False, f"no {BRANCH} branch"
        return False, "fetch failed: " + _first_line(out)
    rc, out = _git(["-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], tmp, secrets)
    if rc != 0:
        return False, "checkout failed: " + _first_line(out)
    return True, ""


def copy_in(src: Path, root: Path) -> tuple[list[str], list[str]]:
    """Copy the MANIFEST files of src (a checkout of the branch) into root. Returns (copied, refused): anything not
    in MANIFEST, unsafe ('..', absolute), or reached through a link (the file or any folder on its way) is refused
    and never written."""
    src, root = Path(src), Path(root)
    copied, refused = [], []
    for rel in _walk(src):
        if not allowed(rel) or _through_link(root, rel):
            refused.append(rel)
            continue
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, dest)
        copied.append(rel)
    return copied, refused


def _through_link(root: Path, rel: str) -> bool:
    """True when root/rel, or any folder between root and it, is a symbolic link."""
    p = root
    for part in PurePosixPath(rel).parts:
        p = p / part
        if p.is_symlink():
            return True
    return False


def _size_mb(base: Path, rels: list[str]) -> float:
    return sum((base / r).stat().st_size for r in rels) / 1e6


# ---------------------------------------------------------------------------------------------- commands

def fetch(root: Path | str = ROOT, strict: bool = False, log=print) -> int:
    """The `assets` branch's MANIFEST files into root. 0 on success or a soft failure (warned); 1 with strict."""
    root = Path(root)
    t0 = time.monotonic()

    def soft(reason: str) -> int:
        log(f"::warning::assets not fetched ({reason})")
        return 1 if strict else 0

    url, opts, secrets = _remote()
    if not os.environ.get("ASSETS_URL") and not os.environ.get("LEDGER_TOKEN") and os.environ.get("GITHUB_ACTIONS"):
        return soft("LEDGER_TOKEN secret missing")
    with tempfile.TemporaryDirectory(prefix="assets_fetch_") as td:
        tmp = Path(td)
        ok, reason = _fetch_branch(tmp, url, opts, secrets)
        if not ok:
            return soft(reason if os.environ.get("LEDGER_TOKEN") or os.environ.get("ASSETS_URL")
                        else f"no LEDGER_TOKEN; {reason}")
        _, sha = _git(["rev-parse", "--short", "HEAD"], tmp, secrets)
        copied, refused = copy_in(tmp, root)
        mb = _size_mb(root, copied)
    try:
        rec = root / TREE_RECORD
        rec.parent.mkdir(parents=True, exist_ok=True)
        rec.write_text(json.dumps({"branch": BRANCH, "commit": sha.strip(), "fetched_at": int(time.time()),
                                   "paths": copied}, indent=1) + "\n")
    except OSError:
        pass
    note = f", {len(refused)} non-manifest paths ignored" if refused else ""
    log(f"assets: fetched {len(copied)} files, {mb:.1f} MB, {time.monotonic() - t0:.1f} s "
        f"({BRANCH} @ {sha.strip() or '?'}){note}")
    if strict and missing(root):
        log("::warning::assets incomplete: " + ", ".join(missing(root)))
        return 1
    return 0


def push(root: Path | str = ROOT, message: str = "", log=print) -> int:
    """This tree's MANIFEST files onto the `assets` branch: commit only if something changed, then push.
    Prints the changed names, never contents. 0 when pushed or unchanged, 1 on failure."""
    root = Path(root)
    mine = files(root)
    if not mine:
        log("assets: nothing to push (no MANIFEST file in this tree)")
        return 1
    url, opts, secrets = _remote()
    with tempfile.TemporaryDirectory(prefix="assets_push_") as td:
        tmp = Path(td)
        ok, reason = _fetch_branch(tmp, url, opts, secrets)
        if not ok:
            if reason != f"no {BRANCH} branch":
                log(f"::error::assets not pushed ({reason})")
                return 1
            shutil.rmtree(tmp / ".git", ignore_errors=True)
            _git(["init", "-q"], tmp, secrets)
            _git(["checkout", "-q", "--orphan", BRANCH], tmp, secrets)
            log(f"assets: starting the {BRANCH} branch")
        for rel in mine:
            d = tmp / rel
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / rel, d)
        _git(["add", "-A", "--"] + sorted({rel.split("/")[0] for rel in mine}), tmp, secrets)
        rc, st = _git(["status", "--porcelain"], tmp, secrets)
        changed = [ln[3:] for ln in st.splitlines() if ln.strip()]
        if not changed:
            log(f"assets: unchanged ({len(mine)} files)")
            return 0
        ident = ["-c", "user.name=" + (os.environ.get("GIT_AUTHOR_NAME") or "board-bot"),
                 "-c", "user.email=" + (os.environ.get("GIT_AUTHOR_EMAIL") or "board-bot@users.noreply.github.com")]
        rc, out = _git(ident + ["commit", "-q", "-m", message or f"Assets: {len(changed)} files updated"],
                       tmp, secrets)
        if rc != 0:
            log(f"::error::assets not pushed (commit failed: {_first_line(out)})")
            return 1
        rc, out = _git(opts + ["push", "-q", url, f"HEAD:refs/heads/{BRANCH}"], tmp, secrets)
        if rc != 0:
            log(f"::error::assets not pushed (push failed: {_first_line(out)})")
            return 1
    log(f"assets: pushed {len(changed)} changed: " + ", ".join(changed))
    return 0


def check(root: Path | str = ROOT, log=print) -> int:
    """Exit 1 naming each missing expected file; 0 when all are in place."""
    miss = missing(root)
    for m in miss:
        log(f"{m} missing: {FETCH_HINT}")
    if not miss:
        log(f"assets: all {len(EXPECTED) + len(EXPECTED_DIRS)} expected in place ({len(files(root))} files)")
    return 1 if miss else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--root", default=str(ROOT))
    f.add_argument("--strict", action="store_true", help="exit 1 when not fetched or incomplete")
    p = sub.add_parser("push")
    p.add_argument("--root", default=str(ROOT))
    p.add_argument("-m", "--message", default="")
    c = sub.add_parser("check")
    c.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        return fetch(a.root, strict=a.strict)
    if a.cmd == "push":
        return push(a.root, a.message)
    return check(a.root)


if __name__ == "__main__":
    sys.exit(main())
