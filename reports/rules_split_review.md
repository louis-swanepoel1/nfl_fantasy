# Review: rules split (independent, t3-review)

Reviewed: branch `claude/rules-split` at bcb066d3 against BASE = `origin/main:CLAUDE.md` (a4632db9, 225 lines, 120,039 bytes, 212 non-blank lines).
Owner decision (26 Dec 2026): "Split it, rules unchanged (Recommended)". Docs-only move: no MAE or pick-right exists and none is claimed.
My proof is a separate throwaway script (not committed); it shares no code with `rules_split_check.py`.

## Verdict: PASS on all nine criteria; "rules unchanged" holds

No blocking finding. Every rule line is byte-identical to the base; what changed is where it loads, and that is the open risk (below).

| | Criterion | Result | Evidence (my own run) |
|---|---|---|---|
| a | every non-blank base line byte-identical in the new CLAUDE.md or exactly one rules file | PASS | 212 of 212 found, 0 missing, 0 duplicated. Only repeats are the four `## ` headings (base 12, 28, 85, 140). No CR bytes anywhere. |
| b | base order kept inside every file | PASS | 0 out-of-order lines in 7 files. Ranges found: keepers 20-25, blend 37-56, injuries 69-81, auto-subs 94-98, waivers 102-113, page 142-144 + 147-181, as registered. |
| c | only new lines: frontmatter, 6 pointers, 1 Working agreement line | PASS | 154 lines not in the base: 147 frontmatter (13+26+23+12+45+28) and 7 in CLAUDE.md. Read each: 6 pointers of the agreed form, 1 Working agreement line quoting the owner. See note N3. |
| d | `docs_check.py --base origin/main` prints 0 missing | PASS | "missing lines and tokens: 0", exit 0. |
| e | every glob matches a tracked file; rules files tracked | PASS | 129 globs, 0 with no match (`git ls-files ':(glob)...'`). `git ls-files .claude/rules` lists 6. `.gitignore` ignores `.claude/worktrees/` only. |
| f | CLAUDE.md under 200 lines and 60,000 bytes | PASS | 138 lines, 52,184 bytes. |
| g | deleting or rewording a moved line fails the checker and its test | PASS | Deleted `.claude/rules/page.md` line 60: `rules_split_check` exit 1 ("1 missing"), `docs_check` exit 1. Re-indented the same line: `rules_split_check` exit 1. Restored with `git checkout`; `git status --short` empty. Tests cover dropped, one character changed, re-indented, in two files, swapped, extra line. |
| h | full offline gate, numpy hidden | PASS (not re-run) | Report shows 177 modules, 4397 tests OK. Last script, test or rule change is 2563b6d8 (19:46 UTC); the report is 11 minutes later and the run took 432 s, so it ran on the final content. I re-ran `gate.py --no-numpy --only tests.test_dev_tools`: 26 tests OK. |
| i | diff scope | PASS | 17 files: CLAUDE.md, 6 rules files, `docs_check.py`, `rules_split_check.py`, `tests/test_dev_tools.py`, `pm-round.js` (+1 line), `reports/rules_detail.md` (+1, −0), and 5 files under `reports/`. Nothing else. |

My counts agree with `reports/rules_split.md` and with both checkers in every number.

The checker compares raw lines (`text.split("\n")`, no strip, no lower-casing); `strip()` is used only to skip blank lines and to read glob values.

## Blocking findings

None.

## Non-blocking findings (for the chief of staff)

### N1. Rules that no longer load with the file they govern (main risk, worst first)

A rules file loads only when a file in its `paths:` is opened. CLAUDE.md pointers name each rules file, but the text itself is absent unless the brief names it.

| # | File opened | Rules files that load | Governing rules that do NOT load (bold lead, file) |
|---|---|---|---|
| 1 | `scripts/model.py` | auto-subs | injuries: "One absence rule on every card, any position", "Later weeks are priced once", "In doubt, not out", "A key teammate in doubt". page: "Future lineups" (5 citations, including the one-function rest-of-season rule), "Practice line on the opened row". waivers: "K/DEF streams", "Bids". blend: "Runs on the standard library". |
| 2 | `scripts/waivers.py` | waivers | page: "Waivers:", "Go for it band", "Keeper stashes", "Good stashes", "Future lineups" (9 citations; this file writes Waivers-view text). injuries: "One absence rule on every card, any position", "In doubt, not out", "Later weeks are counted at what players deliver". |
| 3 | `scripts/own_model.py` | none | blend: "Two fit tests registered, both off", "own_model's inputs are not shifted". page: "No expert-rank value leaves the model". |
| 4 | `scripts/keepers.py` | keepers | page: "Keepers (More)", "Keeper stashes". |
| 5 | `scripts/matrix.py` | injuries | page: "Teammates out are named", "Schedule tags: shown, not priced". |
| 6 | `scripts/bid_value.py` | waivers | injuries: "Later weeks are counted at what players deliver". page: "One fact, one place, in the fewest marks". |
| 7 | `scripts/league_sim.py` | none | page: "League (More):". |
| 8 | `scripts/qb_context.py` | none | injuries: "In doubt, not out". |
| 9 | `scripts/stakes.py` | waivers | page: "One fact, one place, in the fewest marks" (`stakes.marks`). |
| 10 | `scripts/suggestions.py` | auto-subs, page | waivers: "A claim valued from a later week". |
| 11 | `scripts/build_board.py` | none | none cited by name. |
| 12 | `index.html`, `tests/test_page.py`, `scripts/returns.py`, `scripts/blend_model.py`, `scripts/trades.py` (keepers + page) | as listed | none found. |

Rows 1 to 3 are the ones to act on: `model.py` and `waivers.py` are the hubs for injuries and page text, and `own_model.py` loads nothing. The always-loaded page rules (Culture, "Phone first", "Decision first" with the 140-character cap, "KISS") stayed in CLAUDE.md, which limits the damage for page text.

### N2. References whose sense changed (text is unchanged; not rewritten)

- CLAUDE.md (base 68), "Value": "recalibrated for RB/WR/TE with a final-report line (below)". The line it points to ("Recalibrated chance and plays-hurt discount", base 69) is now in `injuries.md`.
- CLAUDE.md (base 35): "the keeper WR dynasty rank (League, above) and the Draft board's expert order (Page)". The keeper text is now in `keepers.md` (base 23) and the Draft board text in `page.md`.
- CLAUDE.md (base 31): "the Blend model ... where its switch is on (below)". The parent bullet is still below; its per-position detail is in `blend.md`.
- `page.md` (base 165): "rule 8's start test". Rule 8's body is now in `waivers.md`, which does not load with page files.
- `page.md` (base 177): "no keepers (they're in Keepers)". Still correct inside `page.md`.
- `injuries.md` (base 70) "rule 3" and `auto-subs.md` (base 97) "rule 5": still correct (rule 3 is in CLAUDE.md; rule 5's body is in the same file).
- `waivers.md` (base 102): "the 11 Dec one-liner below" and "Block moves, below" both still resolve inside `waivers.md` (base 102, 112).
- CLAUDE.md (base 9): "this file's full text" and "this file rules" now mean CLAUDE.md plus the rules files. The one added line in `reports/rules_detail.md` says so; CLAUDE.md line 9 itself does not.
- "(d: ...)" pointers name `rules_detail.md` sections and a bold lead, so none changed. The moved sub-bullets keep their bold leads and each rules file repeats its `## ` heading; their parents (base 19, 36, 68, 93, 101, 141, 145, 146) are in CLAUDE.md, always loaded. Each moved bullet reads on its own.

### N3. The Working agreement line adds one obligation

"... every brief names the rules files the job needs." This extends the existing rule that briefs name `rules_detail.md` sections. It is inside the registered allowance and is the mitigation for N1, but it is new wording the owner has not seen.

### N4. The checker's default base breaks after the merge

`rules_split_check.py --base origin/main` compares against whatever `origin/main:CLAUDE.md` is. Once this branch is merged that is the split file, and the check fails: run with `--base HEAD` today it prints "0 missing, 95 errors". After the merge it must be run with `--base a4632db9` (prints "0 missing, 0 errors"). The offline tests use synthetic text and are not affected.

### N5. The checker does not pin the pointer wording

Any CLAUDE.md bullet with a bold lead that contains `` `.claude/rules/ `` counts as a pointer, and only the count (7) is checked. A reworded pointer, or one swapped for a rule sentence that names a rules file, would pass.

### N6. CI

`board.yml` `paths-ignore` lists `CLAUDE.md` but not `.claude/rules/**`, so a merge that touches only a rules file starts a build (`.github/` was out of scope here).

## Globs

| Rules file | Globs | With 0 matches | Tracked files matched (sum over globs) |
|---|---|---|---|
| auto-subs.md | 10 | 0 | 10 |
| blend.md | 23 | 0 | 78 |
| injuries.md | 20 | 0 | 23 |
| keepers.md | 9 | 0 | 14 |
| page.md | 42 | 0 | 47 |
| waivers.md | 25 | 0 | 31 |

Each pointer sits directly after its parent line (base 19, 36, 68, 93, 101, 141) with its block's indent, and the six paths each pointer names are the first six of that file's frontmatter.

## Sizes (bytes / lines / bytes ÷ 4.1)

| File | Bytes | Lines | ~Tokens |
|---|---|---|---|
| CLAUDE.md before | 120,039 | 225 | 29,278 |
| CLAUDE.md after | 52,184 | 138 | 12,728 |
| page.md | 26,810 | 85 | 6,539 |
| waivers.md | 14,748 | 42 | 3,597 |
| blend.md | 14,114 | 48 | 3,442 |
| injuries.md | 8,398 | 38 | 2,048 |
| keepers.md | 5,564 | 20 | 1,357 |
| auto-subs.md | 4,325 | 20 | 1,055 |
| All seven | 126,143 | 391 | 30,767 |

The report's table is confirmed.

What a job loads now, against 120,039 bytes before:

| Job | Loads | Bytes | ~Tokens | vs before |
|---|---|---|---|---|
| Page (`index.html`, `display.py`) | CLAUDE.md + page | 78,994 | 19,267 | −34% |
| Page touching `suggestions.py` | + auto-subs | 83,319 | 20,322 | −31% |
| Waivers (`waivers.py`, `stakes.py`) | CLAUDE.md + waivers | 66,932 | 16,325 | −44% |
| Blend (`blend_model.py`) | CLAUDE.md + blend | 66,298 | 16,170 | −45% |
| `model.py` only | CLAUDE.md + auto-subs | 56,509 | 13,783 | −53% (and see N1 row 1) |
| Everything | all seven | 126,143 | 30,767 | +5% |
