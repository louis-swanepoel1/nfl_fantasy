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
- **Status:** complete. Files: `scripts/features_store.py`, `tests/fs_synth.py` (synthetic league, two toy groups, the planted leak), `tests/test_features_store.py` (23 tests: T1, T2, T3 leak by name and the `<` -> `<=` mutation, T5, T8, interrupted build byte-identical, reader, matrix join, formula, fold fill). All pass, numpy hidden included.
- **Deliberate break:** `keys[mid] < cut` -> `<=` in `features_store._n_before` failed 8 tests (T1, T2, view tests, ...); restored.
- **Decisions** (design ambiguities): listed in the module docstring of `scripts/features_store.py` (12 items: the as-of rule's `known` meaning, one file per (table, season, group), resume rule, deterministic `built`, header `group`/`cov`, x_* formulas as strings, `fold_mean` needs `train` or `fill`, substring ban, default tw/gm universe from `schedule`, `fs_facts.load(seasons)` for the CLI).
- **Next:** job 2 (facts): `scripts/fs_facts.py` must provide `load(seasons) -> features_store.Facts` with sources added by `Facts.add(source, cls, rows)`, each row carrying `known=(season, week)` (+ `utc` for same-week pre-game classes), and a `schedule` source with game_id, season, week, home, away, kickoff_utc.
- **Resume / check:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2 && python3 -m unittest tests.test_features_store -v`. Not in any CI list yet (a later phase wires it in).

## Owner's answers on the design's questions (option cards, 5 Dec 2026)
- **Q1 training job:** yes. A separate weekly job may fit a tree or blend and save it as data; the build and site stay standard library.
- **Q2 2026 scheme:** yes. Carry last season, move with the play caller, estimate from blitz, box and what the defense allows; re-test February 2027.
- **Q4 play callers:** use the hand-kept list, keep a dated copy in the ledger each week, fall back to the last game's caller.
- **Q7 ties:** within 1 SE the simpler model wins (linear, then trees, then a blend).
- **Q3, Q5, Q6:** not asked; the design's recommendations stand (store not committed; Week 1 rows built and scored separately; ledger explanations by input group).
