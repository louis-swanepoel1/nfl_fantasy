# Foundation Phase 2, job 5 (play-by-play role detail): status

Branch `claude/foundation-p2-j5`, worktree `.claude/worktrees/fj5`.

## Done
1. **The pass** (`scripts/fs_facts_pbp.py`): one streaming pass a season -> `pbp_player` and `pbp_team` facts
   (class game), cached at `.cache/fs_role/pbp_role_{s}.json.gz` keyed by the source file's size, mtime and VERSION.
   2025: 2.1 s cold, 33 MB peak. Targets equal nflverse stats for every 2025 player-game; carries for every non-QB.

2. **Features** (`scripts/fsg/role.py`): groups `role` (pw, 194 columns) and `role_team` (tw, 67 columns).
3. **Tests** (`tests/test_fs_role.py`, 23; fixture `tests/fixtures/fs_role/plays.csv`, 361 plays, six games,
   hand-counted): pass, cache and refresh, features, T1/T2 on the fixture and the synthetic league. With
   test_features_store and test_fs_facts: 88 OK, numpy hidden too.
   Correction: an earlier version of this file said that changing `_coach_table`'s `known < cut` to `<=` fails
   tests. It does not, and cannot: a schedule record of the row's own week only maps a coach to that week's games,
   whose `pbp_team` records (class game) the view never shows. The comparison is redundant; it is kept with a
   comment saying so.

4. **Real data:** every season 2019-2026 passed and cached (`.cache/fs_role/`; 2019 fetched through
   `sources.Fetcher` into `.cache/play_by_play_2019.csv.gz`). 2026 was the cached file to Week 11 while the stats
   ran to Week 13; it is now refetched (review fix 2) into `.cache/play_by_play_2026.csv.gz`, Weeks 1-13. Pass 1.1-2.6 s a
   season, under 40 MB. Features on 2025 (player_stats + snaps + pbp 2024-25): load 6 s, all 6,041 pw rows 3.9 s,
   T1 for Week 10 on the real season: no difference.

## Review fixes
1. **Name clash with job 4 (fixed).** `p_adot_*` (7 columns) renamed `p_pbp_adot_*`: air yards over targets with
   air yards, where job 4's `p_adot` divides by all targets. Every pw and tw name was compared with job 4's
   registry (`claude/foundation-p2-j4`, 2,292 names) and job 3's (82): no other clash. `role.PREFIXES` declares
   this group's prefixes; `test_names_inside_declared_prefixes` fails on any name outside them (checked by
   reverting the rename).

2. **Current-season play-by-play never refreshed (fixed).** (a) `fs_facts_pbp.add` passes the current season's
   latest played week (the latest `player_stats` week; only the latest season) to `season_facts`; with
   `fetch=True` a file that stops before it is refetched through `Fetcher` (into the cache root; the newest file
   wins), at most once per `REFRESH_AGE` (6 h). Finished seasons are never refetched; offline, the lag is logged.
   Real run: 2026 refetched, Weeks 1-13, 2.2 s. (b) `fsg/role.py` keeps a played game without play-by-play in
   place: every window holding it is null (value and `_n`), never shifted; new flags `p_role_pbp_missing_l4`/`_s`
   and `t_pbp_missing_l4`/`_s` count such games. Week 14 of 2026 (refreshed) and Week 18 of 2025: 0 flagged.
   Tests: `test_current_season_refetched_when_behind_the_stats`, `test_refetch_waits_after_a_recent_fetch`,
   `test_played_game_without_pbp_nulls_its_windows`.
3. **Surviving mutations (fixed).** The fixture's P10 carry is now at exactly the 5-yard line (guards `ylf <= 5`;
   counts unchanged); two 2024 games were added (2024 Weeks 16-17) and KC WR3 plays 5 of the 6 games, missing 2025
   Week 2 (`test_last_four_played_skip_a_missed_game`; with the WR's 6 games, `[-5:]` fails too). The `<=`
   claim is corrected above.
4. **Nits (done).** The team `car` (denominator of `t_rb_car_sh`) is documented to include QB scrambles.
   Positions are as of the game (his `player_stats` line's position; bio as fallback;
   `test_position_as_of_the_game`). "Played" is now job 4's rule: a weekly stats line (`player_stats`; a team's:
   `team_stats`); snaps and play-by-play no longer make a game played.
   Every fix was proved once by reverting it (8 mutations, all caught).

## Remaining
- Nothing in job 5. For integration: `fs_facts.load` should call `fs_facts_pbp.add(facts, span)` (a change to a
  shared file: not made here); the review job.

## Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj5 && git pull -q origin claude/foundation-p2-j5`; then the next
remaining step. Check the pass: `python3 scripts/fs_facts_pbp.py check 2025 --no-cache`.
