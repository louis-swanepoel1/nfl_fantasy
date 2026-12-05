# Foundation Phase 2, job 5 (play-by-play role detail): status

Branch `claude/foundation-p2-j5`, worktree `.claude/worktrees/fj5`.

## Done
1. **The pass** (`scripts/fs_facts_pbp.py`): one streaming pass a season -> `pbp_player` and `pbp_team` facts
   (class game), cached at `.cache/fs_role/pbp_role_{s}.json.gz` keyed by the source file's size, mtime and VERSION.
   2025: 2.1 s cold, 33 MB peak. Targets equal nflverse stats for every 2025 player-game; carries for every non-QB.

## Remaining
2. `scripts/fsg/role.py` (role features at the windows; dropped RB inputs; team role features).
3. `tests/test_fs_role.py` + `tests/fixtures/fs_role/` (~200 plays, hand-counted), T1/T2, numpy hidden, the break.

## Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj5 && git pull -q origin claude/foundation-p2-j5`; then the next
remaining step. Check the pass: `python3 scripts/fs_facts_pbp.py check 2025 --no-cache`.
