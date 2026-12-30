# Faster smoke: where the browser gate's time goes (t1, research)

Faster-smoke round 1, task t1 (owner, 30 Dec 2026: "Accept it, speed up the test (Recommended)"; "Never skip, disable or weaken a test"). This step ran on Opus because its Fable call failed (owner, 26 Dec 2026: "Carry on on Opus (Recommended)"). Changes nothing live: no file under tests/, .github/, scripts/, index.html or data/ changed.

**No MAE or pick-right score exists for a test-harness change, and none is claimed.** The measure is wall time and pass/fail.

Machine: 4 shared CPUs, OPENBLAS_NUM_THREADS=1, REQUIRE_BROWSER=1, node v22 + playwright as installed, HEAD 2f9298d4 (= origin/main 7618b016 for tests/ and index.html). Scratch harness (not committed): a unittest runner recording each test's wall time, a `node` shim first on PATH logging every call's start, end, exit code and label, and a work-queue runner (fork, N processes, longest test first from the serial run).

## Headline

| Run | Ids | Workers | Wall s | Result | Load (1-min) start → end |
|---|---|---|---|---|---|
| serial | all (BEFORE, per-test harness) | 1 | **2123** | {'ok': 139, 'skip': 2} | 0.01 → 1.84 |
| par_all | all | 4 | **751** | {'ok': 139, 'skip': 2} | 0.96 → 8.61 |
| par_guardmixed | guard + mixed | 4 | **376** | {'ok': 114, 'skip': 2} | 6.45 → 9.39 |
| par_guard | guard | 4 | **220** | {'ok': 92, 'skip': 2} | 9.39 → 8.76 |
| par_break | break | 4 | **331** | {'ok': 25} | 8.76 → 8.85 |

Guard set serial (from the serial run's per-test times, not re-run): guard 710 s, guard + mixed 1057 s.
CI (GitHub, 'Browser smoke test (gate)' step, last five runs): 2,497, 2,222, 2,420, 2,389, 2,010 s; the serial local run (2,123 s) is in the same range, so local numbers are a fair proxy for CI's 4-vCPU ubuntu-latest runner.
All 141 ids ran in every serial and parallel run: 139 pass, 2 skip in both (`test_live_board_if_built`: no data/board.json locally, runs in CI after the build; `test_lineup_starts_on_the_first_screen_on_every_built_board`: needs PAGE_BOARDS, which board.yml never sets, so it skips in CI too). No failure, timeout or flake in 911 parallel node calls (longest 64.5 s, under its 120 s subprocess timeout).

## Per class (serial run)

| Class | Tests | Wall s | Node calls | Node s | Python s |
|---|---|---|---|---|---|
| guard | 94 | 710 | 147 | 616 | 94 |
| mixed | 22 | 347 | 74 | 336 | 12 |
| break | 25 | 1065 | 161 | 1034 | 31 |
| all | 141 | 2122 | 382 | 1985 | 137 |

Classes come from each test's node calls: guard = every smoke call passed (or no browser: 6 static or build-output tests); break = every smoke call failed on purpose; mixed = a passing render plus deliberate-failure calls. Node is 94% of the time; Python (fixture builds) 137 s in all. Break tests are 25 of 141 ids but 50% of the time (1,065 s): 161 calls, several waiting out Playwright's default waits on a deliberately broken page (4 calls over 25 s, the longest 63 s).
Mixed tests' passing renders: 32 calls, 145 s. Each is the precondition of that test's own breaks (the same fixture must pass before the edit must fail); 5 share a label with a guard test (`no qb changes`, `qb changes`, `timing`) but use their own fixtures and expectations, so none is a plain duplicate of a guard render.

## The 20 slowest tests (serial)

| Wall s | 4-worker s | Node calls | Node s | Class | Test |
|---|---|---|---|---|---|
| 260.6 | 342.5 | 16 | 254.5 | break | `test_start_sit_deliberate_breaks` |
| 140.7 | 162.4 | 14 | 135.2 | break | `test_playoff_rules_are_load_bearing` |
| 76.2 | 97.6 | 5 | 74.3 | break | `test_start_sit_next_game_breaks` |
| 71.8 | 95.5 | 21 | 70.8 | break | `test_each_rule_broken_on_purpose_fails` |
| 64.9 | 93.1 | 4 | 63.4 | break | `test_future_weeks_name_breaks` |
| 59.6 | 89.5 | 15 | 59.1 | break | `test_a_row_that_repeats_itself_fails_the_smoke_test` |
| 54.8 | 69.1 | 6 | 52.5 | break | `test_wrap_live_breaks` |
| 52.8 | 72.1 | 10 | 52.0 | break | `test_draft_board_rules_are_load_bearing` |
| 42.3 | 54.7 | 6 | 41.2 | mixed | `test_mate_out_card` |
| 40.8 | 56.0 | 9 | 40.3 | break | `test_the_go_for_it_rules_are_load_bearing` |
| 36.7 | 52.8 | 9 | 36.2 | mixed | `test_caller_changes_alert_and_notes` |
| 33.5 | 44.0 | 8 | 33.0 | break | `test_a_broken_schedule_tag_fails_the_smoke_test` |
| 30.9 | 36.0 | 8 | 27.3 | guard | `test_playoff_boards_render` |
| 29.6 | 36.4 | 2 | 28.9 | mixed | `test_start_sit_note_stays_out` |
| 29.2 | 31.4 | 4 | 9.5 | guard | `test_one_build_status_for_every_board` |
| 27.2 | 36.2 | 6 | 24.9 | guard | `test_rows_add_to_the_starters_total` |
| 26.2 | 34.6 | 6 | 25.8 | break | `test_a_flat_or_misplaced_range_bar_fails_the_smoke_test` |
| 25.4 | 36.8 | 6 | 24.9 | break | `test_the_stud_heir_rules_are_load_bearing` |
| 25.4 | 35.5 | 6 | 24.9 | mixed | `test_qb_changes_deliberate_breaks` |
| 25.2 | 39.4 | 6 | 24.5 | break | `test_a_wrong_number_bar_or_total_for_a_player_in_doubt_fails_the_smoke_test` |

## Inside one smoke call (the full board, `test_full_board`'s board and expect)

Instrumented scratch copy of tests/smoke.mjs (every Page and Locator method wrapped with timers), two runs, 4.30 and 4.33 s wall each:

| Part | ms | Count |
|---|---|---|
| node start + playwright import | ~100 | 1 |
| chromium.launch | 56-59 | 1 |
| newContext + newPage | ~70 | 2 (light, dark) |
| page.goto (page loads) | 69-74 | 2 (no reload) |
| fixed sleeps (waitForTimeout) | 0 | 0 on this path |
| page.click (re-render per view) | 2,157 | 62 |
| $$eval / evaluate / $eval / $ (checks) | 1,359 | 516 |
| waitForFunction | 222 | 30 |
| other (textContent, isVisible, fill, close) | ~260 | |

Chromium launch and page loads are under 5% of a call; fixed sleeps total 1.35 s across all of smoke.mjs and smoke_extra.mjs (4 × 150-300 ms + 2 × 100-300 ms, on optional paths). The time is the checks themselves (clicking through views in light and dark and reading the DOM). Sharing one browser across calls would save under 0.2 s a call (~75 s over 382 calls serial): not worth the moving parts. The lever is running calls side by side.

## Parallel safety

- Every render writes to its own `tempfile.TemporaryDirectory`; smoke.mjs serves on port 0 (no fixed port); screenshots only when SHOTS_DIR / TIMING_SHOTS are set. No test writes under the repo.
- setUpClass only probes node + playwright (Page) or builds two timing fixtures in memory (WeekTiming); no order dependence seen: all ids pass in serial order and in longest-first order across 4 processes. The only environment reads are REQUIRE_BROWSER, PAGE_BOARDS, SHOTS_DIR, TIMING_SHOTS; no test mutates os.environ (mock.patch is in-process).
- Under 4 workers each test runs 1.41× slower (load ~9 on 4 CPUs: each call is a chromium with several processes), so 4 workers give 2.8×, not 4×.
- Files read (audit hook, 4-worker run): 135 tests read data/returns_params.json and data/line_estimate_params.json (private assets, fetched in CI by scripts/assets.py); `test_matrix_board` (guard) reads data/models/blend_* and .cache/matrix_rows_*. All 25 break tests read private asset files; none reads data/board.json or data/boards. Whether they also pass without the assets was not tested here, so a separate job should fetch them as the build job does.
- Build outputs: only `test_live_board_if_built` (data/board.json) needs the build; `test_lineup_starts_on_the_first_screen_on_every_built_board` reads PAGE_BOARDS only (skips in CI today). Both are guard tests and stay in the build job.

**A separate job running the break tests needs:** actions/checkout, `python3 scripts/assets.py fetch` with LEDGER_TOKEN, setup-python 3.12, setup-node 20, `npm install --no-save --no-audit --no-fund playwright@1.63.0` and `npx playwright install --with-deps chromium`, REQUIRE_BROWSER=1, FAST_BUILD=0. No data cache, no ledger, no build.

## Recommendation for t2

Parallel alone does not reach the bar: all 141 ids on 4 workers took 751 s (> 600), because the break tests' critical path is long (`test_start_sit_deliberate_breaks` alone: 261 s serial, 342 s under load). The split alone does not either: guard + mixed serial is 1057 s.
**Split + parallel reaches it with the fewest moving parts:** the build job's pre-deploy step runs the guard and mixed tests (116 ids, every passing render, including the mixed tests' own breaks) on 4 workers: **376 s** locally (guard alone 220 s). The 25 break tests run in their own job, started alongside the build on pull_request and push (4 workers: 331 s; serial 1065 s). Make deploy `needs: [build, <break job>]` (accepting skipped on schedule runs) so a push to main still waits for every break test without lengthening the build: the break job finishes well inside the build job's offline tests + build (~10-13 min in CI).
The split marker should be data, not names: e.g. a `BREAK_TESTS` id list or a module split checked by a test that the union equals the 141 ids. One runner (work queue over test ids, fork, longest first) serves both steps. Keep every subprocess timeout and Playwright wait as is: the slow break calls are Playwright's default waits on broken pages, and lowering them is out of scope (owner: never weaken a test).

## Result (t3 scored, PM review 30 Dec 2026)

**Primary `shipped_pre_deploy_gate` (pre-registered 1b574a44, before any measurement): PASS on all five criteria.** No MAE or pick-right score exists for a test-harness change and none is claimed; `protocol.verdict` needs paired per-row errors, so it does not apply: the registered measure is pass/fail.

| Criterion | Result |
|---|---|
| 1. AFTER (board.yml build step, `python tests/run_smoke.py --set guard --workers 0 tests.test_page tests.test_week_timing_page`, 4 workers) under 600 s | 343.5 s and 356.0 s, median **349.8 s** (BEFORE, origin/main's gate one at a time, back to back: **2,252 s**; 6.4x). Fresh checker's own run: 327.0 s |
| 2. Union of ids run on pull_request and push to main = BEFORE's 141, all passing, no new skips | guard 116 + breaks 25, overlap 0, union = origin/main's 141 ids; same 2 skips before and after (`test_live_board_if_built`: no local build, runs in CI after the build; the PAGE_BOARDS dev check, skipped on main too) |
| 3. No assertion, expectation, smoke*.mjs check or timeout removed or lowered | tests/ diff: one import and 25 `@on_purpose` lines; `test_private_assets_ci` made stricter (smoke-breaks must fetch first); three new files; no `*.mjs` change |
| 4. A "slot" break in index.html fails the pre-deploy command | "Your lineup slots": exit 1, 111 failures (t3 226 s; checker 216 s) |
| 5. pr_ready three PASS lines | full gate both modes: 4,822 tests OK (numpy 395 s; no numpy 369 s, skipped=104); docs PASS; merge PASS |

Every variant (diagnostics, never adoptable):

| Variant | Result |
|---|---|
| before_per_test | 2,123 s serial; 382 browser calls, 1,985 s in node; guard 94 tests 710 s, mixed 22 tests 347 s, break 25 tests 1,065 s |
| parallel_only | all 141 on 4 workers: 751 s, over the bar |
| split_only | guard + mixed serial 1,057 s (from per-test times), over the bar; on 4 workers 376 s |
| breaks_job_time | smoke-breaks command, 25 tests on 4 workers: 323 s (t2), 327.9 s (t3), 320.2 s (checker); off the deploy path |

Design as shipped: deploy still `needs: build` only (owner first, 30 Nov; `tests/test_ci_gate.py`), so t1's idea of deploy waiting on smoke-breaks was not taken; smoke-breaks runs beside the build on every pull request and push. Open, and on main too: a "Bench slot" group header passes the smoke test (scope of this project was runner, marker, sharding and CI wiring only).

## Test ids by class

**Break (25):** `test_a_broken_schedule_tag_fails_the_smoke_test`, `test_a_flat_or_misplaced_range_bar_fails_the_smoke_test`, `test_a_mark_or_chip_on_the_wrong_basis_fails_the_smoke_test`, `test_a_row_that_repeats_itself_fails_the_smoke_test`, `test_a_wrong_number_bar_or_total_for_a_player_in_doubt_fails_the_smoke_test`, `test_build_status_breaks`, `test_dec24_page_trims_breaks`, `test_dec4_changes_reverted_fail_the_smoke_test`, `test_draft_board_rules_are_load_bearing`, `test_effect_chips_after_kickoff_fail_the_smoke_test`, `test_future_weeks_name_breaks`, `test_playoff_rules_are_load_bearing`, `test_rest_of_season_one_basis_break`, `test_smoke_counts_suggestions_by_the_pages_rule`, `test_start_sit_deliberate_breaks`, `test_start_sit_next_game_breaks`, `test_suggestion_words_are_capped_on_the_page`, `test_the_free_agent_check_outside_how_this_works_fails_the_smoke_test`, `test_the_go_for_it_rules_are_load_bearing`, `test_the_return_note_is_load_bearing`, `test_the_stud_heir_rules_are_load_bearing`, `test_unlisted_practice_note_is_neutral`, `test_waivers_after_kickoff_rule_is_load_bearing`, `test_wrap_live_breaks`, `test_each_rule_broken_on_purpose_fails`

**Mixed (22):** `test_a_waiver_rows_fallback_reads_the_boards_cut_for_his_position`, `test_caller_changes_alert_and_notes`, `test_each_week_on_its_own_follows_the_clock`, `test_every_importance_class_has_a_label`, `test_future_and_waiver_rows_show_the_healthy_number_in_doubt`, `test_go_for_it_rank_names_the_week_after_kickoff`, `test_good_stashes_render`, `test_late_swap_words_are_capped_on_the_page`, `test_lineup_starts_on_the_first_screen_under_three_long_suggestions`, `test_matchup_board`, `test_mate_out_card`, `test_pick_hunt_board`, `test_qb_changes_deliberate_breaks`, `test_qb_changes_rows_line_up_with_the_header`, `test_start_sit_note_stays_out`, `test_start_sit_unconfirmed_game_stays_this_week`, `test_the_page_reads_the_boards_in_doubt_flag`, `test_the_pages_fallback_reads_the_boards_cut`, `test_three_short_suggestions_all_show_with_nothing_folded`, `test_a_game_the_build_saw_final_is_final_on_a_slow_clock`, `test_a_held_last_game_keeps_the_matchup_unsettled`, `test_the_hero_reads_the_published_matchup_state`

**Guard (94):** `test_a_board_without_schedule_fields_still_draws`, `test_a_board_without_the_check_draws_no_list`, `test_a_flagged_waiver_row_says_return_yards`, `test_a_free_agent_qb_renders_in_best_adds_and_your_moves`, `test_a_player_in_doubt_shows_his_healthy_number`, `test_a_waiver_row_shows_its_keeper_mark`, `test_auto_sub_board`, `test_auto_sub_slot_board`, `test_best_adds_after_his_game`, `test_build_status`, `test_build_warnings_only_in_how_this_works`, `test_dec4_page_changes`, `test_draft_board`, `test_draft_board_for_another_team_and_without_picks`, `test_full_board`, `test_go_for_it_band`, `test_hurt_in_his_last_game_is_listed_not_out`, `test_keepers_view_with_a_gamble_list`, `test_late_swap_deadline_once`, `test_league_default_owner`, `test_league_other_team`, `test_league_stale_team`, `test_life_support_only_when_the_season_is_in_danger`, `test_lineup_starts_on_the_first_screen_on_every_built_board`, `test_live_board_if_built`, `test_matrix_board`, `test_no_board_score_prints_no_total`, `test_no_complementary_percentages`, `test_one_build_status_for_every_board`, `test_one_source_every_view`, `test_one_win_chance_on_this_week`, `test_opponent_kicked_off_since_the_build_comes_off_his_total`, `test_photos_strip_usage_and_dry_lines`, `test_plan_board`, `test_played_board`, `test_playoff_boards_render`, `test_playoff_future_lineups_list_no_game_weeks`, `test_playoff_later_week_with_same_rounded_odds`, `test_playoff_picker_records_come_from_teams_json`, `test_playoff_waivers_say_why_no_moves`, `test_practice_notes`, `test_qb_changes_board`, `test_range_bars_are_shaded_by_likelihood`, `test_rest_of_season_one_basis`, `test_rows_add_to_the_starters_total`, `test_rows_are_concise`, `test_schedule_tags_show_beside_later_weeks`, `test_sell_line_board`, `test_sparse_board`, `test_stale_board`, `test_start_sit_flow`, `test_start_sit_many_rows`, `test_start_sit_missing_section`, `test_start_sit_without_trades`, `test_start_sit_wrong_week_is_unavailable`, `test_stash_next_block`, `test_stud_heir_line`, `test_stud_heir_reaches_the_published_board`, `test_suggestions_board`, `test_team_score_final_is_points_scored`, `test_team_score_odd_rosters`, `test_team_score_reads_the_same_in_every_view`, `test_teammates_out_not_named_after_kickoff`, `test_the_free_agent_check_shows_in_how_this_works_only`, `test_the_lineup_note_reads_the_boards_cut`, `test_the_questionable_line_sits_last_in_waivers`, `test_the_starter_to_beat_mark_is_on_the_bars_scale`, `test_trade_tools_board`, `test_trades_board`, `test_trades_sparse_board`, `test_waiver_claim_outlives_its_drops_kickoff`, `test_waiver_suggestions_every_state`, `test_waivers_after_kickoff`, `test_waivers_failed_board`, `test_waivers_keeper_stashes`, `test_with_without_line_only_in_the_opened_row`, `test_wrap_frozen_before_the_final_whistle`, `test_wrap_frozen_before_the_review_is_ready`, `test_wrap_frozen_read_before_the_last_games_final`, `test_wrap_frozen_reads_as_a_result`, `test_wrap_live`, `test_wrap_live_drops_last_weeks_suggestions`, `test_wrap_live_read_after_a_kickoff_it_had_to_come`, `test_wrap_live_repeats_are_cut`, `test_wrap_live_sparse`, `test_wrap_live_trailing_without_odds`, `test_wrap_live_without_last_week`, `test_wrap_old_shape`, `test_no_page_text_says_the_owners`, `test_a_board_built_before_the_games_is_right_at_every_moment`, `test_a_board_built_mid_game_read_after_the_game`, `test_a_board_built_mid_slate_is_right_after_it`, `test_an_older_board_without_the_unconfirmed_list_reads_as_before`, `test_an_unconfirmed_long_game_never_reads_final`

Per-test numbers (wall, node calls, node s, Python s, 4-worker wall): reports/runs/faster-smoke/timing.json. Registry results appended for before_per_test, parallel_only, split_only (reports/registry/faster_smoke_20261230.jsonl).
