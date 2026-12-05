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

4. **Real data:** every season 2019-2026 passed and cached (`.cache/fs_role/`; 2019 fetched through
   `sources.Fetcher` into `.cache/play_by_play_2019.csv.gz`; 2026 is the cached file, Weeks 1-11). Pass 1.1-2.6 s a
   season, under 40 MB. Features on 2025 (player_stats + snaps + pbp 2024-25): load 6 s, all 6,041 pw rows 3.9 s,
   T1 for Week 10 on the real season: no difference.

## Review fixes
1. **Name clash with job 4 (fixed).** `p_adot_*` (7 columns) renamed `p_pbp_adot_*`: air yards over targets with
   air yards, where job 4's `p_adot` divides by all targets. Every pw and tw name was compared with job 4's
   registry (`claude/foundation-p2-j4`, 2,292 names) and job 3's (82): no other clash. `role.PREFIXES` declares
   this group's prefixes; `test_names_inside_declared_prefixes` fails on any name outside them (checked by
   reverting the rename).

## Remaining
- Nothing in job 5. For integration: `fs_facts.load` should call `fs_facts_pbp.add(facts, span)` (a change to a
  shared file: not made here); the review job.

## Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj5 && git pull -q origin claude/foundation-p2-j5`; then the next
remaining step. Check the pass: `python3 scripts/fs_facts_pbp.py check 2025 --no-cache`.
