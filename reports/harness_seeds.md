# Harness: three seeds by default and a PR-ready check (27 Dec 2026)

Owner, 27 Dec 2026 (option card): "Harness: Build both (Recommended)" = three seeds by default for retrained
arms; a PR-ready check (gate both modes, docs_check, merge-tree) and per-branch archive files. Spec:
`reports/harness_review.md` R4 and R5. Registered before any code in
`reports/registry/harness_seeds_20261227.jsonl` (commit 484ec04d), idea `harness_seeds_prready`, primary
`all_seeds_block_and_pr_ready`, pass/fail: a harness change has no MAE or pick-right score and none is claimed.
The registry result is recorded by task 3, not here.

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
