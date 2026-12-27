"""Docs move check: nothing in CLAUDE.md, the .claude/rules files or BACKLOG.md is lost when they are cut down.

Owner, 4 Dec 2026: "Missing things we have done can't happen." A docs cut is a move, never a delete.

Usage: python3 scripts/dev/docs_check.py [--base GIT_REF]
  GIT_REF defaults to the merge base of HEAD and origin/main (the files before the cut).

Checks, all whitespace-normalised:
 1. every non-blank line of the old CLAUDE.md, the old .claude/rules/*.md (the files that exist at GIT_REF;
    a ref without the folder is fine) and the old BACKLOG.md is a whole line of at least one of
    the new CLAUDE.md, .claude/rules/*.md (topic rules files, found at run time; since 26 Dec 2026),
    reports/rules_detail.md, reports/archive/*.md (per-branch archive files, found at run time; since
    27 Dec 2026), BACKLOG.md, reports/backlog_archive.md
    (a CLAUDE.md or rules line rewritten shorter must have its full text in rules_detail.md or an archive file);
 2. every rule-bearing token of the old CLAUDE.md and the old .claude/rules/*.md (backticked names, numbers
    with units or thresholds, quoted phrases) appears in the new CLAUDE.md, a .claude/rules/*.md file,
    rules_detail.md or a reports/archive/*.md file;
 3. every "[ ]" line of the old BACKLOG.md is still open in BACKLOG.md, or sits in the archive ticked with
    a citation: "[x] (built: <file function, report or CLAUDE.md line>)" (or "superseded ...");
 4. the archive holds no uncited "[ ]" line, except a parent line repeated for context that is also in BACKLOG.md.
Archive lines are compared with their citation removed, so a cited line still matches its old text.
Prints a table of counts and any missing lines; exits 1 when anything is missing.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_TARGETS = ["CLAUDE.md", "reports/rules_detail.md", "BACKLOG.md", "reports/backlog_archive.md"]


def rules_files(root=ROOT):
    """The topic rules files (.claude/rules/*.md) present under root, sorted; none is fine."""
    return sorted(p.relative_to(root).as_posix() for p in (Path(root) / ".claude" / "rules").glob("*.md"))


def archive_files(root=ROOT):
    """The per-branch archive files (reports/archive/*.md, README.md left out) under root, sorted; none is fine."""
    return sorted(p.relative_to(root).as_posix() for p in (Path(root) / "reports" / "archive").glob("*.md")
                  if p.name != "README.md")


def targets(root=ROOT):
    """The new files whose lines make up the pool: BASE_TARGETS plus every rules file and archive file found
    at run time."""
    return BASE_TARGETS[:1] + rules_files(root) + BASE_TARGETS[1:2] + archive_files(root) + BASE_TARGETS[2:]


TARGETS = targets()


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def git_show(ref, path, root=ROOT):
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=root, capture_output=True,
                          text=True, check=True).stdout


def old_rules_files(ref, root=ROOT):
    """The .claude/rules/*.md files that exist at ref, sorted; a ref without the folder gives none."""
    out = subprocess.run(["git", "ls-tree", "--name-only", ref, ".claude/rules/"], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    return sorted(p for p in out.split("\n") if p.startswith(".claude/rules/") and p.endswith(".md"))


def old_files(ref, root=ROOT):
    """The files before the cut: CLAUDE.md, BACKLOG.md and every .claude/rules/*.md at ref."""
    return {p: git_show(ref, p, root) for p in ["CLAUDE.md", "BACKLOG.md"] + old_rules_files(ref, root)}


def new_files(root=ROOT):
    return {p: (Path(root) / p).read_text() for p in targets(root)}


CITE = re.compile(r"\[x\] \((?:built|superseded)[^()]*\) ")


def uncite(line):
    return CITE.sub("[ ] ", line, count=1)


def lines(text):
    """Each line as written and with its citation removed (an old line already ticked "[x] (built: ...)" in
    BACKLOG.md matches itself)."""
    raw = [l for l in text.split("\n") if norm(l)]
    return {norm(uncite(l)) for l in raw} | {norm(l) for l in raw}


def tokens(text):
    toks = set(re.findall(r"`[^`\n]+`", text))
    toks |= set(re.findall(r'"[^"\n]{3,}"', text))
    toks |= set(re.findall(r"[−+-]?\d[\d.,]*\s?(?:%|px|×|x\b|\+|KB|MB| characters| hours| minutes| days| weeks| games| points| SE)", text))
    toks |= set(re.findall(r"\b\d+\.\d+\b", text))
    return {norm(t) for t in toks}


def check(new, old):
    """Rows of (check, items, missing) and the missing lines and tokens, from the new files (path -> text, as
    new_files gives) and the old ones (path -> text, as old_files gives)."""
    pool = set().union(*(lines(t) for t in new.values()))
    missing = {}
    rows = []
    old_rules = sorted(p for p in old if p.startswith(".claude/rules/"))
    for name, paths in [("CLAUDE.md", ["CLAUDE.md"]), ("BACKLOG.md", ["BACKLOG.md"]),
                        (".claude/rules/*.md", old_rules)]:
        if not paths:
            continue
        ol = [norm(l) for p in paths for l in old[p].split("\n") if norm(l)]
        miss = [l for l in ol if l not in pool]
        missing[f"line: {name}"] = miss
        rows.append((f"{name} lines", len(ol), len(miss)))
    old_c = old["CLAUDE.md"]
    rules = [p for p in new if p.startswith(".claude/rules/")]
    archives = [p for p in new if p.startswith("reports/archive/")]
    rule_text = norm("\n".join([new["CLAUDE.md"]] + [new[p] for p in rules] + [new["reports/rules_detail.md"]]
                               + [new[p] for p in archives]))
    toks = tokens(old_c)
    miss = sorted(t for t in toks if t not in rule_text)
    missing["token: CLAUDE.md"] = miss
    rows.append(("CLAUDE.md rule tokens", len(toks), len(miss)))
    if old_rules:
        rtoks = tokens("\n".join(old[p] for p in old_rules))
        rmiss = sorted(t for t in rtoks if t not in rule_text)
        missing["token: .claude/rules/*.md"] = rmiss
        rows.append((".claude/rules/*.md rule tokens", len(rtoks), len(rmiss)))
    only_claude = norm(new["CLAUDE.md"])
    bt = {t for t in toks if t.startswith("`")}
    rows.append(("  backticked names not in new CLAUDE.md (in rules_detail; info)", len(bt),
                 sum(t not in only_claude for t in bt)))
    rules_only = norm("\n".join(new[p] for p in rules))
    rows.append(("  of which found in a .claude/rules file (info)", len(bt),
                 sum(t not in only_claude and t in rules_only for t in bt)))
    old_b = old["BACKLOG.md"]
    open_items = [norm(l) for l in old_b.split("\n") if "[ ]" in l]
    nb = {norm(l) for l in new["BACKLOG.md"].split("\n")}
    arch = new["reports/backlog_archive.md"].split("\n")
    cited = {norm(uncite(l)) for l in arch if CITE.search(l)}
    moved = [l for l in open_items if l not in nb]
    miss = [l for l in moved if l not in cited]
    missing["open item neither in BACKLOG.md nor cited in the archive"] = miss
    rows.append(("BACKLOG '[ ]' lines", len(open_items), len(miss)))
    rows.append(("  of which ticked in the archive with a citation (info)", len(moved), 0))
    bad = [norm(l) for l in arch if "[ ]" in l and l.lstrip().startswith("-") and norm(l) not in nb]
    missing["uncited '[ ]' line in the archive"] = bad
    rows.append(("uncited '[ ]' lines in the archive", sum("[ ]" in l for l in arch), len(bad)))
    return rows, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None)
    a = ap.parse_args()
    base = a.base or subprocess.run(["git", "merge-base", "HEAD", "origin/main"], cwd=ROOT, capture_output=True,
                                    text=True, check=True).stdout.strip()
    rows, missing = check(new_files(ROOT), old_files(base, ROOT))
    print(f"base {base[:10]}")
    print(f"{'check':<72}{'items':>7}{'missing':>9}")
    for r in rows:
        print(f"{r[0]:<72}{r[1]:>7}{r[2]:>9}")
    total = sum(len(v) for v in missing.values())
    for k, v in missing.items():
        for l in v:
            print(f"MISSING {k}: {l[:160]}")
    print(f"missing lines and tokens: {total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
