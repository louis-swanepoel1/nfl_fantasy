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
- **Done:** registry and `@feature`, `AsOf` view, Facts container (truncate, poison), table writer/reader, manifest, `matrix`, CLI, discovery, checks T1/T2/T5/T8 as functions (`scripts/features_store.py`).
- **Next:** synthetic league and toy groups (`tests/fs_synth.py`), then `tests/test_features_store.py` (T1, T2, T3, T5, T8, interrupted build).
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p2 && python3 -m unittest tests.test_features_store -v`.
