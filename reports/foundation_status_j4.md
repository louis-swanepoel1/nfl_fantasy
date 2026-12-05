# Foundation Phase 2, job 4 (Player windows and profile): status

- **Branch / worktree:** `claude/foundation-p2-j4`, `.claude/worktrees/fj4`.
- **Files:** `scripts/fsg/player.py` (group `player`), `tests/test_fs_player.py` (14 tests), `tests/fixtures/fs_player/hand.json`.
- **Done:** window engine (l1 l2 l4 l8 s ps c h2 h4; per-player state in `view.memo`, extended game by game, rebuilt when out of order or a lagged source arrives); S1, snaps, usage expected points, PFR and Next Gen Stats means; 33 rates raw, `_n` and shrunk; source counts; games with the team and the expected QB; profile (age, size, combine, draft, experience); level and form variants via `own_model`. 2,292 columns (QB 1,619; RB/WR/TE 1,569).
- **Tests:** T1/T2 via `FS.truncation_check` / `FS.poison_check` on the synthetic league with every source added; hand fixtures for each window type, rates and shrinkage, a lagged source, a rookie, the profile, the QB count, the level variants. All pass with numpy hidden, with `tests.test_features_store` and `tests.test_fs_facts` (79 tests).
- **Deliberate break:** `_state` read S1 games with `known <= (season, week)` through the facts' back door: T1, T2 and seven hand tests failed; restored, `__pycache__` deleted, all pass.
- **Remaining:** the real-data run (2025) and the final report.
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj4 && python3 -m unittest tests.test_fs_player tests.test_features_store tests.test_fs_facts`. Real run: a scratch script building group `player` for 2025 with `fs_facts.load([2025], sources=[...])` and a weekly-roster pw universe (job 3 owns the real universe), root in the scratchpad.
