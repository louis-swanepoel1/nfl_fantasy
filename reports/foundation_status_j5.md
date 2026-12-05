# Foundation Phase 2, job 5 (play-by-play role detail): status

Branch `claude/foundation-p2-j5`, worktree `.claude/worktrees/fj5`.

## Done
1. **The pass** (`scripts/fs_facts_pbp.py`): one streaming pass a season -> `pbp_player` and `pbp_team` facts
   (class game), cached at `.cache/fs_role/pbp_role_{s}.json.gz` keyed by the source file's size, mtime and VERSION.
   2025: 2.1 s cold, 33 MB peak. Targets equal nflverse stats for every 2025 player-game; carries for every non-QB.

2. **Features** (`scripts/fsg/role.py`): groups `role` (pw, 192 columns) and `role_team` (tw, 65 columns).
3. **Tests** (`tests/test_fs_role.py`, 17; fixture `tests/fixtures/fs_role/plays.csv`, 245 plays, hand-counted):
   pass, cache, features, T1/T2 on the fixture and the synthetic league. With test_features_store and test_fs_facts:
   82 OK, numpy hidden too. Break: `_coach_table` reading own-week records (`<=`) fails test_team and both T1/T2.

## Remaining
4. A real-data spot check (2025 rows through the features) and the final report.

## Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj5 && git pull -q origin claude/foundation-p2-j5`; then the next
remaining step. Check the pass: `python3 scripts/fs_facts_pbp.py check 2025 --no-cache`.
