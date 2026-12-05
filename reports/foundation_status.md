# Foundation rebuild: status

- **Phase:** 1, inventory and design (branch `claude/foundation-p1`, worktree `.claude/worktrees/foundation`).
- **Deliverable:** `reports/foundation_design.md` (sections 1-7, see the brief `reports/foundation_brief.md`).
- **Done:** status file; sections 1 (inventory) and 2 (scheme inputs) of `reports/foundation_design.md`; probes in `scripts/dev/foundation_probes/`.
- **Last commit:** "Foundation P1: section 2" (see `git log -1`).
- **Next step:** section 3 (store schema), then 4 (bake-off), 5 (runtime), 6 (risks and questions), 7 (Phase 2 work list). The "design in ten lines" at the top states the intended content of each; keep its counts (variants, jobs) in step with sections 4 and 7.

## Resume
1. `cd /home/user/nfl_fantasy/.claude/worktrees/foundation && git pull -q origin claude/foundation-p1`
2. Read `reports/foundation_brief.md`, then this file, then whatever exists of `reports/foundation_design.md`.
3. Continue with the first section listed under "Next step". After each section: update this file, commit only `reports/foundation_*.md` (and `scripts/dev/foundation_probes/`), push `claude/foundation-p1`.
4. Phase 1 writes no model or feature-store code. Don't touch `CLAUDE.md`, `BACKLOG.md`, `index.html`, `.github/`, `scripts/` (except `scripts/dev/foundation_probes/`), `data/`, `tests/`.
