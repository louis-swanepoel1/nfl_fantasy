"""Rules split check: CLAUDE.md split into CLAUDE.md + .claude/rules/*.md with every rule word for word.

Owner, 26 Dec 2026: "Split it, rules unchanged (Recommended)": the rules stay word for word, moved into topic
files loaded by path; the chief of staff checks nothing is lost.

Usage: python3 scripts/dev/rules_split_check.py [--base GIT_REF]   (GIT_REF defaults to a4632db9, the registered BASE: main before the split)

Checks, byte-exact (no whitespace normalising; blank lines are ignored):
 (a) every non-blank line of the base CLAUDE.md is a whole line of the new CLAUDE.md or of a rules file;
 (b) a base line found in more than one file, or twice in one, is an error unless it starts with "## "
     (a repeated section heading) or is itself repeated in the base;
 (c) inside each file the base lines keep their base order;
 (d) every line not in the base is listed as an exception with its file: allowed are the YAML frontmatter at
     the top of a rules file, and in CLAUDE.md lines that start (after optional spaces) with "- **" and
     contain "`.claude/rules/" (pointers and the Working agreement line); anything else is an error;
     CLAUDE.md must hold exactly EXPECTED_POINTERS such lines;
 (e) each rules file has frontmatter with a non-empty paths: list, and every glob matches a tracked file;
 (f) every .claude/rules/*.md is tracked by git and not ignored;
 (g) CLAUDE.md has fewer than MAX_LINES lines and fewer than MAX_BYTES bytes;
 (h) prints a size table (bytes, lines, round(bytes / 4.1) tokens).
Prints "rules split: N missing, N errors"; exits 1 if either is above 0.
"""
import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAUDE = "CLAUDE.md"
RULES_DIR = ".claude/rules"
EXPECTED_POINTERS = 7
MAX_LINES = 200
MAX_BYTES = 60000
TOKEN_BYTES = 4.1


def split_lines(text):
    """Lines exactly as written (no trailing newline, nothing stripped)."""
    out = text.split("\n")
    if out and out[-1] == "":
        out.pop()
    return out


def blank(line):
    return line.strip() == ""


def frontmatter(lines):
    """(index of the closing '---', paths list) for a block opened by '---' on the first line; (None, [])
    when there is no such block."""
    if not lines or lines[0] != "---":
        return None, []
    for i in range(1, len(lines)):
        if lines[i] == "---":
            break
    else:
        return None, []
    paths, in_paths = [], False
    for l in lines[1:i]:
        if re.match(r"^paths:\s*$", l):
            in_paths = True
        elif in_paths and re.match(r"^\s+-\s+", l):
            g = re.sub(r"^\s+-\s+", "", l).strip()
            if len(g) >= 2 and g[0] == g[-1] and g[0] in "\"'":
                g = g[1:-1]
            if g:
                paths.append(g)
        elif re.match(r"^\S", l):
            in_paths = False
    return i, paths


def pointer(line):
    """A CLAUDE.md line allowed beyond the base: a bullet with a bold lead that names a rules file."""
    return bool(re.match(r"^ *- \*\*", line)) and "`.claude/rules/" in line


def check_split(base_text, files, claude=CLAUDE, expected_pointers=None):
    """files: {name: text} of the new CLAUDE.md and every rules file. Returns a dict with
    missing (base lines short of their base count), errors (strings) and exceptions ((file, line) pairs)."""
    base = [l for l in split_lines(base_text) if not blank(l)]
    base_count = Counter(base)
    base_pos = {}
    for i, l in enumerate(base):
        base_pos.setdefault(l, []).append(i)
    found = Counter()
    per_file = {}
    errors, exceptions = [], []
    for name in sorted(files, key=lambda n: (n != claude, n)):
        lines = split_lines(files[name])
        start = 0
        if name != claude:
            end, _ = frontmatter(lines)
            if end is not None:
                exceptions += [(name, l) for l in lines[:end + 1]]
                start = end + 1
        mine = Counter()
        last = -1
        for l in lines[start:]:
            if blank(l):
                continue
            if l not in base_count:
                if name == claude and pointer(l):
                    exceptions.append((name, l))
                else:
                    errors.append(f"(d) line not in the base, {name}: {l[:160]}")
                continue
            mine[l] += 1
            nxt = [p for p in base_pos[l] if p > last]
            if nxt:
                last = nxt[0]
            else:
                errors.append(f"(c) out of base order, {name}: {l[:160]}")
        per_file[name] = mine
        found.update(mine)
    for l, n in found.items():
        if n > base_count[l] and not l.startswith("## "):
            where = [f for f, c in per_file.items() if c[l]]
            errors.append(f"(b) base line in {n} places (base has {base_count[l]}), {', '.join(where)}: {l[:160]}")
    missing = [l for l in base_count if found[l] < base_count[l]]
    if expected_pointers is not None:
        n = sum(f == claude for f, _ in exceptions)
        if n != expected_pointers:
            errors.append(f"(d) {claude} has {n} lines beyond the base, expected {expected_pointers}")
    return {"missing": missing, "errors": errors, "exceptions": exceptions}


def glob_re(glob):
    """A paths: glob as a regex over a whole repo path: '**/' any folders (or none), '**' anything,
    '*' anything but '/', '?' one character but '/'."""
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r"\Z")


def check_paths(files, tracked, claude=CLAUDE):
    """(e): every rules file has a non-empty paths: list and each glob matches a tracked path."""
    errors = []
    for name in sorted(files):
        if name == claude:
            continue
        end, paths = frontmatter(split_lines(files[name]))
        if end is None or not paths:
            errors.append(f"(e) {name}: no frontmatter with a non-empty paths: list")
            continue
        for g in paths:
            rx = glob_re(g)
            if not any(rx.match(t) for t in tracked):
                errors.append(f"(e) {name}: glob {g!r} matches no tracked file")
    return errors


def check_size(text, name=CLAUDE):
    """(g): fewer than MAX_LINES lines and MAX_BYTES bytes."""
    n, b = len(split_lines(text)), len(text.encode())
    errors = []
    if n >= MAX_LINES:
        errors.append(f"(g) {name} has {n} lines, limit under {MAX_LINES}")
    if b >= MAX_BYTES:
        errors.append(f"(g) {name} has {b} bytes, limit under {MAX_BYTES}")
    return errors


def size_rows(base_text, files, claude=CLAUDE):
    """(h): (label, bytes, lines, tokens, paths count) for base, new CLAUDE.md, each rules file, total."""
    def row(label, text, npaths=""):
        b = len(text.encode())
        return (label, b, len(split_lines(text)), round(b / TOKEN_BYTES), npaths)
    rows = [row(f"{claude} (base)", base_text), row(f"{claude} (new)", files[claude])]
    for name in sorted(n for n in files if n != claude):
        rows.append(row(name, files[name], len(frontmatter(split_lines(files[name]))[1])))
    tb = sum(r[1] for r in rows[1:])
    rows.append(("total new", tb, sum(r[2] for r in rows[1:]), round(tb / TOKEN_BYTES), ""))
    return rows


def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=check)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="a4632db9492a38fac17d90aec19330858ac3470c")  # the registered BASE; origin/main stops being it once the split merges
    a = ap.parse_args(argv)
    base_text = git("show", f"{a.base}:{CLAUDE}").stdout
    rules = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / RULES_DIR).glob("*.md"))
    files = {CLAUDE: (ROOT / CLAUDE).read_text()}
    files.update({p: (ROOT / p).read_text() for p in rules})
    res = check_split(base_text, files, expected_pointers=EXPECTED_POINTERS)
    tracked = git("ls-files").stdout.splitlines()
    errors = res["errors"] + check_paths(files, tracked) + check_size(files[CLAUDE])
    tracked_set = set(tracked)
    for p in rules:
        if p not in tracked_set:
            errors.append(f"(f) {p} is not tracked by git")
        if git("check-ignore", "-q", "--no-index", p, check=False).returncode == 0:
            errors.append(f"(f) {p} is ignored by git")
    print(f"base {a.base}: {sum(not blank(l) for l in split_lines(base_text))} non-blank lines; "
          f"{len(rules)} rules files")
    print(f"{'file':<34}{'bytes':>9}{'lines':>7}{'tokens':>8}{'paths':>7}")
    for r in size_rows(base_text, files):
        print(f"{r[0]:<34}{r[1]:>9,}{r[2]:>7}{r[3]:>8,}{r[4]!s:>7}")
    print(f"exceptions (lines not in the base): {len(res['exceptions'])}, "
          f"in {CLAUDE}: {sum(f == CLAUDE for f, _ in res['exceptions'])}")
    for f, l in res["exceptions"]:
        if f == CLAUDE:
            print(f"EXCEPTION {f}: {l}")
    for l in res["missing"]:
        print(f"MISSING (a): {l[:160]}")
    for e in errors:
        print(f"ERROR {e}")
    print(f"rules split: {len(res['missing'])} missing, {len(errors)} errors")
    return 1 if res["missing"] or errors else 0


if __name__ == "__main__":
    sys.exit(main())
