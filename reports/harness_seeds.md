# Harness: three seeds by default and a PR-ready check (27 Dec 2026)

Owner, 27 Dec 2026 (option card): "Harness: Build both (Recommended)" = three seeds by default for retrained
arms; a PR-ready check (gate both modes, docs_check, merge-tree) and per-branch archive files. Spec:
`reports/harness_review.md` R4 and R5. Registered before any code in
`reports/registry/harness_seeds_20261227.jsonl` (commit 484ec04d), idea `harness_seeds_prready`, primary
`all_seeds_block_and_pr_ready`, pass/fail: a harness change has no MAE or pick-right score and none is claimed.
The registry result is recorded once, by task 3 (`Registry.record`, summary below).

## Verdict: PASS (primary `all_seeds_block_and_pr_ready`, every lettered item met)

No MAE or pick-right number exists for this change: it alters no model, decision rule, board field or switch,
so none is claimed (fixed in the registration before any code).

| Item | Verdict | Command: last line |
|---|---|---|
| R4a DEFAULT_SEEDS 3; register stores seeds (3 when refits, none for deterministic arms; old files load) | PASS | `python3 -m unittest tests.test_protocol`: `OK` (61 tests) |
| R4b seed_merge median seed + seed_z; season_check blocks only on every seed ((-2.3,-1.0,-1.0) no, (-2.3,-2.1,-2.6) yes, -2.0 no) | PASS | same run (class `Seeds`) |
| R4c control 0: single-seed season_check, season_guard, verdict identical to origin/main; 51 old tests unmodified | PASS | `test_single_seed_control_equals_origin_main`: OK; `git diff origin/main -- tests/test_protocol.py`: no removed line |
| R4d seed_spread beside each season's z | PASS | `test_seed_spread_text`: OK |
| R4e mutation all->any and DEFAULT_SEEDS fail a test | PASS | `python3 scripts/dev/mutate.py <spec>`: `2 of 2 caught` |
| R5a pr_ready.py: gate both modes, docs_check, merge-tree, three lines, exit 1 on any failure; mocked tests | PASS | `python3 -m unittest tests.test_dev_tools.PrReady`: `Ran 11 tests ... OK` |
| R5b reports/archive/ with README; docs_check reads it (tests both ways); one rules_detail pointer, nothing moved | PASS | `python3 -m unittest tests.test_dev_tools`: OK (class `DocsArchive`); `mutate.py`: `4 of 4 caught`; rules_detail `2 0` lines vs origin/main |
| R5c pm-round.js COMMON test line and seed count; checker runs pr_ready.py; CLAUDE.md Tests one line | PASS | `node --check .claude/workflows/pm-round.js`: no output, exit 0; `git diff origin/main -- CLAUDE.md`: one added line under Tests |
| G pr_ready.py three PASS lines on the finished branch; no own_model.py, sim*.py, derived_calib.py, data/ in the diff | PASS | lines below; `git diff --stat origin/main...HEAD` matches none of those paths |

Final run, `python3 scripts/dev/pr_ready.py` (no flags) at c90c0851 (exit 0; the report and registry commits after it touch only reports/, re-checked with docs_check and merge-tree), verbatim:
```
gate: PASS | numpy: Ran 4476 tests in 470.958s OK (skipped=3) | no numpy: Ran 4476 tests in 466.852s OK (skipped=103)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```
Both modules with numpy hidden (`PYTHONPATH=<nonp> python3 -m unittest tests.test_dev_tools tests.test_protocol`):
`Ran 105 tests ... OK (skipped=4)`; with numpy: `OK`.

Not done: no archive entry exists yet (no CLAUDE.md or rules line was replaced on this branch, so
`reports/archive/2026-12-27-claude-harness-seeds-prready.md` was not created); no tree or boosted arm was
re-run on three seeds (the rule applies to the next registration that refits); the weekly training job and
Actions minutes are unchanged; the 27 Dec owner line reaches main with `claude/derive-constants`, not this
branch; nothing pushed.

## Task 1: R4, three seeds by default (`scripts/protocol.py`, `tests/test_protocol.py`)

What was built (standard library):
- `protocol.DEFAULT_SEEDS = 3`. `Registry.register(idea, variant, spec, primary=True, seeds=None, refits=False)`:
  `refits=True` (the arm refits trees or boosted models) gives 3 seeds unless `seeds` is set; `seeds` is
  written on the line only when set, so deterministic arms and every existing registry file are unchanged;
  `seeds < 1` raises. `entry()` returns `seeds` (None when absent); `registry_table` shows "primary, 3 seeds"
  in the Role cell, other rows as before.
- `protocol.seed_merge({seed: per_season})`: each season is the median-z seed's comparison (lower middle for
  an even count) plus `seed_z`, every seed's z sorted; a season missing from a seed, without rows or without
  a computable z adds no z.
- `protocol.season_check`: a comparison with 2+ `seed_z` values is clearly worse only when every value is
  below `SEASON_BLOCK_Z` (-2.0, unchanged; exactly -2.0 does not block); its row carries `seed_z`. Without
  `seed_z` (or one value) the old code path runs unchanged.
- `protocol.seed_spread(d)`: "z -1.0 (seeds -2.3 to -1.0, 3)", or "z -1.0" for one seed. Used by
  `season_block_reason` (the only place protocol printed a season's z; single-seed text identical). Protocol
  had no season-by-season printer, so `protocol.season_line(per_season)` was added (one line per season with
  rows, the spread beside each z).
- `verdict`: `seasons[...]` carries `seed_z` when several seeds ran; given a `registry_entry` with `seeds` N
  and a scored season with fewer seed z's, the result adds `seeds: {registered, run}` (information only,
  never a refusal).
- Docs, additions only: one bullet in CLAUDE.md "How a change is adopted", the full wording under
  "Adoption" in `reports/rules_detail.md` Part 2, one line in `reports/derivation_protocol.md` section 7.

| Item | Result | Evidence (command: last line) |
|---|---|---|
| R4a DEFAULT_SEEDS 3; register stores seeds (3 for refits, N when given, none for deterministic; old files load); entry and table show it | PASS | `python3 -m unittest tests.test_protocol`: `OK` (61 tests; `Seeds.test_default_seeds_is_three`, `test_register_stores_seeds_only_for_refitting_arms`) |
| R4b seed_merge median seed + seed_z; season_check blocks only on every seed: (-2.3,-1.0,-1.0) no block, (-2.3,-2.1,-2.6) block with seed_z, exactly -2.0 no block | PASS | same run (`test_seed_merge_picks_the_median_seed`, `test_one_seed_below_the_cut_does_not_block`, `test_every_seed_below_the_cut_blocks_and_carries_seed_z`, `test_exactly_the_cut_on_one_seed_does_not_block`) |
| R4c control 0: single-seed season_check, season_guard and verdict identical to origin/main; the 51 old tests unmodified and passing | PASS | `test_single_seed_control_equals_origin_main` loads `git show origin/main:scripts/protocol.py` and compares 8 comparison fixtures, 3 plain-z fixtures, with and without a cause, 6 verdict argument sets (registry entries included), JSON-equal; `git diff origin/main -- tests/test_protocol.py` has no removed line |
| R4d seed_spread beside each season's z | PASS | `test_seed_spread_text`; `season_block_reason` and `season_line` use it |
| R4e mutation all->any and DEFAULT_SEEDS fail a test | PASS | `python3 scripts/dev/mutate.py <spec>`: `2 of 2 caught` (M1 any: `tests.test_protocol.Seeds.test_exactly_the_cut_on_one_seed_does_not_block`; M2 DEFAULT_SEEDS 1: `tests.test_protocol.Seeds.test_default_seeds_is_three`) |

Numpy hidden (`PYTHONPATH=<nonp>`): `python3 -m unittest tests.test_protocol`: `OK (skipped=4)` (61 tests; the 4
skips are the old numpy-only Harness tests). Docs: `python3 scripts/dev/docs_check.py --base origin/main`:
`missing lines and tokens: 0`. Gate: `PYTHONPATH=<nonp> python3 scripts/dev/gate.py --no-numpy`:
`Ran 4458 tests in 449.231s ... OK (skipped=103)` (179 modules, network blocked, numpy hidden).

Found on the way: `tests/test_longer_history_protocol.py` reverse-applies the stored
`reports/longer_history_protocol.patch` to `scripts/protocol.py`, so edits inside that patch's context lines
(the end of `season_check`'s and `verdict`'s docstrings, `verdict`'s "seasons" literal) broke 5 of its tests in
the first gate run. The seed notes there are now code comments outside the patch's context and `verdict`
adds `seed_z` to "seasons" after the literal; the patch reverse-applies again (`git apply -R --check`: OK) and
the suite passes. A later edit to protocol.py has the same trap.

Files: `scripts/protocol.py`, `tests/test_protocol.py` (additions only), `CLAUDE.md` (one bullet),
`reports/rules_detail.md` (one bullet under Adoption), `reports/derivation_protocol.md` (one line). Nothing
under data/, no model, no board build, no switch.

## Task 2: R5b, per-branch archive files and docs_check reading them

What was built (standard library):
- `reports/archive/README.md`: one line saying what the folder is (replaced CLAUDE.md and `.claude/rules`
  wording, one new file per branch `<yyyy-mm-dd>-<branch>.md` with `/` written as `-`, lines verbatim under a
  heading naming their source file, never edit another branch's file). No archive entry yet.
- `scripts/dev/docs_check.py`: `archive_files(root)` (reports/archive/*.md, sorted, README.md left out, none is
  fine) joins `targets()`, so the line pool reads them; the token text reads them too. The old
  `.claude/rules/*.md` at the base ref (`old_rules_files`, `git ls-tree`; a ref without the folder gives none)
  are now compared: their own line row and token row in the table. `check(new, old)` was split out of `main`
  for offline tests (`new_files`, `old_files`); output format and the last line unchanged.
- One pointer line at the top of rules_detail.md "Superseded CLAUDE.md wording"; one sub-bullet under
  CLAUDE.md "When a rule changes"; a docs_check section in `scripts/dev/README.md`. Additions only.

| Item | Result | Evidence (command: last line) |
|---|---|---|
| R5b archive folder with a README line | PASS | `reports/archive/README.md` (1 line) |
| R5b docs_check reads reports/archive/*.md for the line and token checks; CLAUDE.md line in an archive file passes, nowhere fails; same pair for a rules line; token only in an archive passes; no folder works; old rules files read at the base ref (temp git repo) | PASS | `python3 -m unittest tests.test_dev_tools`: `Ran 33 tests ... OK` (new class `DocsArchive`, 7 tests); same with numpy hidden: `OK` |
| R5b breaking the rule fails a test | PASS | `python3 scripts/dev/mutate.py <spec>`: `4 of 4 caught` (A1 targets without archive files, A2 line pool without them, A3 token text without them, A4 old rules not compared) |
| R5b rules_detail.md: one pointer line, no existing text moved | PASS | `git diff --numstat origin/main -- reports/rules_detail.md`: `2 0` (task 1's Adoption line + this pointer; 0 deletions) |
| docs check on this branch | PASS | `python3 scripts/dev/docs_check.py --base origin/main`: `missing lines and tokens: 0` (old rules: 247 lines, 1102 tokens, 0 missing) |
| gate, numpy hidden | PASS | `python3 scripts/dev/gate.py --no-numpy`: `Ran 4465 tests in 461.819s ... OK (skipped=103)` |

## Task 3: R5a and R5c, the PR-ready check, the workflow and CLAUDE.md lines

What was built (standard library):
- `scripts/dev/pr_ready.py` (executable, usage in the docstring): from the repo root it runs `gate.py`,
  `gate.py --no-numpy`, `docs_check.py --base REF` and `git merge-tree --write-tree --name-only HEAD REF`
  (git 2.43: exit 0 clean, 1 conflicts; conflicted names read up to the blank line before the messages).
  `--base REF` (default origin/main), `--only tests.mod ...` passed to both gate runs, `--verbose` (each
  tool's command and tail on stderr; stdout keeps the three lines). One function per check returning
  (ok, line): `check_gate` (via `gate_mode`), `check_docs`, `check_merge`, then `main`. A gate run is a PASS
  only with exit 0 and an `OK` verdict on its `Ran` line; no `Ran` line, `FAILED` with exit 0, `OK` with a
  non-zero exit, a tool that cannot start (OSError) and a timeout (2400 s per gate run, 600 s otherwise) are
  FAILs naming why, never a crash. Exit 0 only when all three pass.
- `tests/test_dev_tools.py` class `PrReady` (11 tests, `subprocess.run` mocked, no real gate run): all pass
  (three exact lines, exit 0, the four commands), each single failure (numpy gate, no-numpy gate, docs, merge
  conflict naming the files) with the other two lines unchanged, a missing `Ran` line (exit 1 and exit 0),
  FAILED with exit 0, OK with exit 2, OSError and timeout, `--only`/`--base` passed through, exactly three
  stdout lines in every case. `tests.test_dev_tools` is already on board.yml's offline unittest line, so the
  gate runs it; no workflow step added.
- `.claude/workflows/pm-round.js`: COMMON gains the test line ("Tests: run scripts/dev/pr_ready.py ...; paste
  its three lines") and, in its Adoption line, the seed count (3 seeds for any arm that refits trees or
  boosted models, `protocol.DEFAULT_SEEDS`; a season blocks only below z -2 on every seed; name the seed
  count in the acceptance test). The checker's check 2 now runs pr_ready.py and pastes its three lines
  (`--only <modules>` for a narrow branch); check 3 keeps the numpy-free PYTHONPATH gate run. Nothing else
  changed; `node --check`: exit 0.
- CLAUDE.md "## Tests": one added line (before a PR, `python3 scripts/dev/pr_ready.py`; paste its three
  lines). `scripts/dev/README.md`: a pr_ready section. BACKLOG.md: one added sub-bullet (harness R4 and R5
  built, awaiting review). No line replaced or deleted, so no archive file.

Hand mutations of pr_ready.py (restored after each): `all` -> `any` in main's exit code: 8 PrReady failures
(caught); a gate PASS on exit code alone (verdict ignored): missed at first, so
`test_failed_with_a_zero_exit_fails` was added, now caught (1 failure).

Registry: `reports/registry/harness_seeds_20261227.jsonl` holds the register line and one result line
(summary PASS, items R4a-R4e, R5a-R5c, G).

## PM review (27 Dec 2026)

Verdict from the registration (pass/fail; `protocol.verdict` scores no model here, so no MAE or pick-right
number exists and none is claimed): **PASS**, primary `all_seeds_block_and_pr_ready`, the only variant
registered and the only one run. Every lettered item re-checked at d42d7e02:
- `PYTHONPATH=<nonp> python3 -m unittest tests.test_protocol tests.test_dev_tools tests.test_longer_history_protocol`:
  `Ran 124 tests ... OK (skipped=4)`.
- `python3 scripts/dev/pr_ready.py --only tests.test_dev_tools tests.test_protocol tests.test_longer_history_protocol`, exit 0:
  `gate: PASS | numpy: Ran 124 tests in 3.475s OK | no numpy: Ran 124 tests in 2.919s OK (skipped=4)` /
  `docs: PASS | missing lines and tokens: 0` / `merge: PASS | no conflicts with origin/main`.
  The full run (4476 tests, both modes) is task 3's at c90c0851 and the fresh checker's numpy-hidden gate
  (`Ran 4476 ... OK (skipped=103)`); later commits touch only reports/.
- Seed rule by hand through `seed_merge` + `season_check`: (-2.3, -1.0, -1.0) no block; (-2.3, -2.1, -2.6)
  blocks with `seed_z [-2.6, -2.3, -2.1]`; (-2.0, -2.3, -2.6) no block; `season_line` prints
  `z -1.0 (seeds -2.3 to -1.0, 3)`. `DEFAULT_SEEDS` 3, `SEASON_BLOCK_Z` -2.0 (unchanged).
- `tests/test_protocol.py`: 149 insertions, 0 deletions. The diff touches none of own_model.py, sim*.py,
  derived_calib.py, data/.

Fresh checker: no gaps; its own mutations (all->any, DEFAULT_SEEDS 1, median seed -> lowest seed) each failed
tests. Switches: none touched; every `data/*_switch.json` stands as on main. No step ran on Opus.

Open, for the integrator: the 27 Dec owner line ("Harness: Build both (Recommended)") is in
`reports/owner_decisions.jsonl` on `claude/derive-constants`, not on this branch or main; it was left there
so the two branches do not both append the same line. `reports/registry/rival_demand_20261217.jsonl` does
not load with `protocol.Registry` on main either (older format; not caused here). Edits near the end of
`season_check`'s or `verdict`'s docstring break `reports/longer_history_protocol.patch`'s reverse-apply
(`tests/test_longer_history_protocol.py`).
