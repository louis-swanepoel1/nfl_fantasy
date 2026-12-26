"""Docs move check: nothing in CLAUDE.md or BACKLOG.md is lost when they are cut down.

Owner, 4 Dec 2026: "Missing things we have done can't happen." A docs cut is a move, never a delete.

Usage: python3 scripts/dev/docs_check.py [--base GIT_REF]
  GIT_REF defaults to the merge base of HEAD and origin/main (the files before the cut).

Checks, all whitespace-normalised:
 1. every non-blank line of the old CLAUDE.md and the old BACKLOG.md is a whole line of at least one of
    the new CLAUDE.md, .claude/rules/*.md (topic rules files, found at run time; since 26 Dec 2026),
    reports/rules_detail.md, BACKLOG.md, reports/backlog_archive.md
    (a CLAUDE.md line rewritten shorter must have its full text in rules_detail.md);
 2. every rule-bearing token of the old CLAUDE.md (backticked names, numbers with units or thresholds,
    quoted phrases) appears in the new CLAUDE.md, a .claude/rules/*.md file or rules_detail.md;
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


def targets(root=ROOT):
    """The new files whose lines make up the pool: BASE_TARGETS plus every rules file found at run time."""
    return BASE_TARGETS[:1] + rules_files(root) + BASE_TARGETS[1:]


TARGETS = targets()


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def git_show(ref, path):
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None)
    a = ap.parse_args()
    base = a.base or subprocess.run(["git", "merge-base", "HEAD", "origin/main"], cwd=ROOT, capture_output=True,
                                    text=True, check=True).stdout.strip()
    new = {p: (ROOT / p).read_text() for p in TARGETS}
    pool = set().union(*(lines(t) for t in new.values()))
    missing = {}
    rows = []
    for p in ["CLAUDE.md", "BACKLOG.md"]:
        old = git_show(base, p)
        ol = [norm(l) for l in old.split("\n") if norm(l)]
        miss = [l for l in ol if l not in pool]
        missing[f"line: {p}"] = miss
        rows.append((f"{p} lines", len(ol), len(miss)))
    old_c = git_show(base, "CLAUDE.md")
    rules = [p for p in TARGETS if p.startswith(".claude/rules/")]
    rule_text = norm("\n".join([new["CLAUDE.md"]] + [new[p] for p in rules] + [new["reports/rules_detail.md"]]))
    toks = tokens(old_c)
    miss = sorted(t for t in toks if t not in rule_text)
    missing["token: CLAUDE.md"] = miss
    rows.append(("CLAUDE.md rule tokens", len(toks), len(miss)))
    only_claude = norm(new["CLAUDE.md"])
    bt = {t for t in toks if t.startswith("`")}
    rows.append(("  backticked names not in new CLAUDE.md (in rules_detail; info)", len(bt),
                 sum(t not in only_claude for t in bt)))
    rules_only = norm("\n".join(new[p] for p in rules))
    rows.append(("  of which found in a .claude/rules file (info)", len(bt),
                 sum(t not in only_claude and t in rules_only for t in bt)))
    old_b = git_show(base, "BACKLOG.md")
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
