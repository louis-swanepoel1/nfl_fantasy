# Foundation rebuild: status

- **Phase:** 1, inventory and design: **complete** (branch `claude/foundation-p1`, worktree `.claude/worktrees/foundation`).
- **Deliverable:** `reports/foundation_design.md`, sections 1-7 (inventory, scheme inputs, store schema, bake-off protocol, runtime plan, risks and questions, Phase 2 work list).
- **Done:** all seven sections; probes in `scripts/dev/foundation_probes/` (participation coverage by season, play-caller list, scheme persistence, URL checks, cache coverage).
- **Last commit:** "Foundation P1: section 7 and consistency pass" (see `git log -1`).
- **Next step:** the owner reads section 6.1 (seven questions, each with a recommendation; Phases 2-3 build on the recommendations until he answers). Then Phase 2 starts with job 1 of section 7 on a new branch `claude/foundation-p2`, cut from this one.

## Resume
- Phase 1 needs no resuming. To revise the design: `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p1`, edit `reports/foundation_design.md`, commit only `reports/foundation_*.md` and `scripts/dev/foundation_probes/`, push `claude/foundation-p1`.
- To re-run a probe: `python3 scripts/dev/foundation_probes/<name>.py` (network needed except `probe_cache.py`; `probe_scheme_persistence.py` downloads about 250 MB and takes a few minutes).
- Phase 2 (new agent per job): read `reports/foundation_brief.md`, then `reports/foundation_design.md` sections 3 and 7, then this file. Start a section "Phase 2" below with: job number, done, last commit, next step, the exact command to resume. Jobs run in the order 1 -> 2 -> {3, 4, 5} -> {6, 7, 8} -> 9 -> 10.
- Phase 1 wrote no model or feature-store code and touched nothing outside `reports/foundation_*.md` and `scripts/dev/foundation_probes/`.

## Phase 2 job 1 (Core)
- **Status:** complete, review findings fixed (5 Dec 2026). Files: `scripts/features_store.py`, `tests/fs_synth.py` (synthetic league, toy groups, the planted leaks, a scaled-up league), `tests/test_features_store.py` (38 tests). All pass, numpy hidden included.
- **Review fixes (all done; each test failed with its fix reverted, then restored):**
  1. Module-level caches can't defeat T1/T2: each side runs on `fresh_registry` (freshly executed group modules) and an empty memo; `view.memo` is the legitimate cache, scoped to the Facts object (`TestFreshModules`).
  2. `fold_mean` with a `fill` lacking a column and no `train` raises (`test_fold_fill_without_train_must_cover_every_column`).
  3. The group hash covers the module's whole file; `facts_through` carries `Facts(loader_version=...)` (`test_hash_covers_function_and_module_source`, `test_loader_version_rebuilds`).
  4. `read_table` reads only parts whose group and hash match the manifest; `build` deletes parts of unregistered groups; `matrix` refuses a column no current part holds (`test_old_group_parts_never_read`).
  5. One UTC format (`canon_utc`): offsets converted, date-only and naive times refused (`test_utc_canonical`).
  6. `Facts.add` refuses post-game records known before their own week and pre-game/report/snapshot records without `utc` (`test_add_validates_known_and_utc`).
  7. Formulas may read `o_*`; a direct `d_*` is refused in formulas and `matrix` (`test_formula_over_opponent_and_defense_refused`).
  8. `matrix` fetches each column once per season and compiles formulas once: about 1.5 ms a column a season on 8,160 pw rows (`test_matrix_speed`, limit 25 ms).
  9. `legacy=True` features keep the champion's names and full precision (`test_legacy_full_precision_and_own_names`).
  10. T2 poisons text and booleans too; T1 removes same-week pre-game records not dated before kickoff (`test_text_leaks_caught`; hash test above).
  - Nits: banned tokens `sl`, `fpros` and the word `fantasypros`; `audit` flags `read_table("lb")`; unindexed `records()` is cached on the view as a tuple (`test_nits`).
- **For job 2 (facts):** `Facts(stamps={season: str}, loader_version="<facts code version>")`; every `pregame`/`report`/`snapshot` record needs `utc` (ISO with an offset or `Z`; date-only refused: choose a conservative time); post-game classes need `known >= (season, week)` when the record has those fields. `AsOf.records(source)` without `by` returns a tuple.
- **Decisions:** the module docstring of `scripts/features_store.py` (15 items; 13-15 new with the review fixes).
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2 && python3 -m unittest tests.test_features_store -v`. Not in any CI list yet (a later phase wires it in).

## Owner's answers on the design's questions (option cards, 5 Dec 2026)
- **Q1 training job:** yes. A separate weekly job may fit a tree or blend and save it as data; the build and site stay standard library.
- **Q2 2026 scheme:** yes. Carry last season, move with the play caller, estimate from blitz, box and what the defense allows; re-test February 2027.
- **Q4 play callers:** use the hand-kept list, keep a dated copy in the ledger each week, fall back to the last game's caller.
- **Q7 ties:** within 1 SE the simpler model wins (linear, then trees, then a blend).
- **Q3, Q5, Q6:** not asked; the design's recommendations stand (store not committed; Week 1 rows built and scored separately; ledger explanations by input group).

## Phase 2 job 2 (Facts)
- **Status:** in progress. `scripts/fs_facts.py`: every loader (schedule, results, player and team stats, snaps, usage expected points, PFR x4, Next Gen Stats x3, injuries, weekly rosters, bio, depth charts in both formats, draft, combine), the blocked-field guard, labels `lb` and benchmarks `bm` writers. Runs on the real cache (2025: about 12 s without history).
- **Remaining:** fixtures under `tests/fixtures/fs_facts/`, `tests/test_fs_facts.py`, the deliberate break, the real-season table.
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2 && python3 scripts/fs_facts.py check 2025 --no-history`.
