# Final follow-up: gate and crons (hand-over notes for the page agent; fold into reports/final_followup.md, then delete)

Job final-fu-1-gate, 25 Dec 2026. Registry `reports/registry/final_followup.jsonl`, primary `waitout_pergame_pageclock`
(R1 and R2 here; R3 and F3 are the page agent's). Base for every "before": main at 5c185906. Times are UTC, with SAST
(UTC+2) in brackets where a clock time matters.

## What changed
- `scripts/ci_gate.py`:
  - `WAIT_OUT` = `GAME_LENGTH` + `gameclock.CONFIRM_WAIT` (kickoff + 7 h, gameclock.state's clock final).
  - `FINAL_GRACE` = 30 minutes; `FINAL_WINDOW` = `CONFIRM_WAIT` + `FINAL_GRACE`, so the window runs from 4 h to
    7 h 30. `NEAR` and `window_games` follow.
  - `final_windows`:
    - per game (`feed_status` now returns a tuple of per-game values per kickoff; a single value still stands for
      every game at the kickoff);
    - from `WAIT_OUT` a "not complete" reads as no feed;
    - past `WAIT_OUT`, `MAX_EXTRA` and the pending check look only at builds since `WAIT_OUT`; a finished one closes
      the window;
    - the deployed board's view is read only when there is no build since 7 h.
  - `decide_final` without keywords is unchanged. Every function still never raises. There is still one feed GET a
    run, and the deployed-board GET only when needed.
- `scripts/gameclock.py`: the `CONFIRM_WAIT` comment only.
- `.github/workflows/board.yml`: 16 cron lines and the schedule comments (slot table, long-game and wait-out
  paragraph, minutes).
- Tests:
  - `tests/test_ci_gate.py`:
    - cron-timeline simulator (`wf_crons`, `firings`, `sim_games`, `simulate`, `f1`, `f2`, `month_stops`,
      `base_gate`);
    - new class `FinalFollowUp`;
    - updated `test_clock_constants_cannot_drift`, `test_feed_status_through_gameclocks_parser` (tuples) and
      `test_at_most_one_extra_build_on_the_15_minute_grid` (with every build seeing it unconfirmed, there is now one
      wait-out build at 7 h, and nothing after it).
  - `tests/test_team_news.py`: the final-crons-per-week bounds (≤ 28 Dec–Jan, ≤ 23 Sep–Oct, cost ≤ 66 a week).

## The simulator
- **Crons:** the real crons are parsed from board.yml.
  - Regular crons (minute 10) always build.
  - New-ranks crons are left out.
  - Every other cron runs the real gate path, as `main()` does: `gate_kickoffs`, `window_games`, `feed_status` with
    Sleeper's rows, `site_seen` on the deployed board, then `decide_any`.
- **Builds:**
  - Each build counts. Its board's clock is `gameclock.board_clock` at its start time, with the feed of that moment.
  - A build runs for 8 minutes and is on the site 10 minutes after it starts.
- **Cron delay:** 0, and +15 minutes on every cron.
- **The same simulator runs on the base:** `git show 5c185906:scripts/ci_gate.py` and the base board.yml.

## F0: a normal week (every game complete by 3 h 30)
Every slot gets exactly 1 gate build, and it saw every game final. Every later cron skips, the new ones included.
Slots checked:
- 14 night, Saturday and holiday slots;
- Sun early, Sun late 21:05, Sun late 21:25, EDT Sun early, EDT Sun late 20:05 and 20:25;
- Sun late with 21:05 and 21:25 together.

Test: `test_f0_a_normal_week_builds_once_per_kickoff`.

The Sun early wait-out cron is at 01:03 rather than 01:08. At 01:08 it opened the 21:05 window before 21:25's, which
gave 2 builds for the late slot.

## F1: a feed that never says complete, with a counted build at 4 h 08 that saw it unconfirmed
The table gives the first build that shows the game final. "Before" means no gate build; the figure is the time to the
next regular build.

| slot | kickoff UTC (SAST) | before | crons_only | after (delay 0) | after (+15) | gate builds after |
|---|---|---|---|---|---|---|
| Thu night | Fri 01:15 (03:15) | 14 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| Sun night | Mon 01:20 (03:20) | 14 h 50 | none | 7 h 03 | 7 h 18 | 1 |
| Mon night | Tue 01:15 (03:15) | 14 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| EDT Thu night | Fri 00:15 (02:15) | 15 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| EDT Thu night 2027 | Fri 5 Nov 00:15 | 15 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| EDT Sun night | Mon 00:20 (02:20) | 15 h 50 | none | 7 h 03 | 7 h 18 | 1 |
| EDT Mon night | Tue 00:15 (02:15) | 15 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| Sat night | Sun 01:20 (03:20) | 26 h 50 | none | 7 h 03 | 7 h 03 | 1 |
| Sat night | Sun 01:00 (03:00) | 27 h 10 | none | 7 h 08 | 7 h 23 | 1 |
| Sat night 3 Jan | Sun 01:00 | 27 h 10 | none | 7 h 08 | 7 h 23 | 1 |
| Christmas late | Fri 25 Dec 21:30 (23:30) | 18 h 40 | none | 7 h 08 | 7 h 23 | 1 |
| Christmas night | Sat 26 Dec 01:15 (03:15) | 14 h 55 | none | 7 h 08 | 7 h 23 | 1 |
| Sat 26 Dec late | 21:30 (23:30) | 30 h 40 | none | 7 h 08 | 7 h 23 | 1 |
| Sat 2 Jan late | 21:30 (23:30) | 30 h 40 | none | 7 h 08 | 7 h 23 | 1 |
| Sun early | 18:00 (20:00) | 10 h 10 | none | 7 h 03 | (not asserted) | 1 |
| Sun late 21:05 | 21:05 (23:05) | 7 h 05 (04:10 regular) | 7 h 05 | 7 h 05 regular | 7 h 20 regular | 0 |
| Sun late 21:25 | 21:25 (23:25) | 18 h 45 | none | 7 h 13 | 7 h 00 regular | 1 |
| EDT Sun early | 17:00 (19:00) | 11 h 10 | none | 7 h 08 | 7 h 08 | 1 |
| EDT Sun late 20:05 | 20:05 (22:05) | 8 h 05 | 8 h 05 | 7 h 03 | 7 h 18 | 1 |
| EDT Sun late 20:25 | 20:25 (22:25) | 7 h 45 | 7 h 45 | 7 h 03 | 7 h 18 | 1 |

- **Bar (≤ 7 h 30, exactly one gate build, and it is the last):** it holds in all 14 night, Saturday and holiday
  slots, at both delays. It also holds when two earlier builds both saw the game unconfirmed (the old cap).
  - Tests: `test_f1_a_feed_that_never_says_complete_gets_one_build_by_7_h_30` and
    `test_f1_sunday_slots_get_their_wait_out_build`.
- **Feed turning complete at 6 h 50:** every night slot gets exactly one gate build, by 7 h 30. In every night slot it
  is the 7 h cron's build, because no gated cron runs between 6 h 50 and 7 h there.
  - Test: `test_f1_a_feed_that_turns_complete_at_6_h_50`.
  - Sunday early (EST and EDT) is different: the 6 h 53 team-news cron builds, and the 7 h cron then closes the window.

## F2: Sunday early, 9 games, 8 complete by 3 h 30, one complete in the feed from 4 h 45
| kickoff | delay | before a / b / builds | pooled_status a / b / builds | after a / b / builds |
|---|---|---|---|---|
| EST 18:00 (20:00 SAST) | 0 | 5 h 58 / 5 h 58 / 1 | 4 h 53 / 4 h 53 / 1 | **4 h 23 / 4 h 53 / 2** |
| EST 18:00 | +15 | 6 h 13 / 6 h 13 / 1 | 5 h 08 / 5 h 08 / 1 | 4 h 38 / 5 h 08 / 2 |
| EDT 17:00 (19:00 SAST) | 0 | 5 h 58 / 5 h 58 / 1 | 4 h 53 / 4 h 53 / 1 | **4 h 08 / 4 h 53 / 2** |
| EDT 17:00 | +15 | 6 h 13 / 6 h 13 / 1 | 5 h 08 / 5 h 08 / 1 | 4 h 08 / 5 h 08 / 2 |

- **Bars (a ≤ 4 h 30, b ≤ 5 h 30, c ≤ 2):** all three hold at delay 0, in both kickoff times
  (`test_f2_one_long_game_does_not_hold_back_the_other_early_games`).
- **With a 15-minute delay:** the EST (a) is 4 h 38, over the bar. The first cron after the 4 h mark is 22:23, so the
  only way to meet (a) under a delay would be a cron at about 22:08. That is not added (open point).

## Diagnostics (recorded in the registry)
- **`crons_only`** (the new crons, base gate): F1 has no gate build in any night slot. The window shuts at 7 h and "not
  complete" keeps it waiting, so the gate change is needed.
- **`pooled_status`** (the new crons, status pooled per kickoff): F2 gives a = b = 4 h 53 with 1 build (+15: 5 h 08).
  (a) fails and (b) holds.
  - Per-game status costs at most one extra fast build per multi-game kickoff, when a game is still "not complete"
    at the first post-4 h cron.

## Mutations (`scratchpad/mut/run.py`: copy of the tree, network-free, numpy hidden; failing tests listed)
| id | mutation | failing tests |
|---|---|---|
| M1 | no wait-out ("not complete" still waits past 7 h) | test_f1_a_feed_that_never_says_complete_gets_one_build_by_7_h_30, test_f1_sunday_slots_get_their_wait_out_build, test_the_gates_wait_out_is_the_clocks_final, test_wait_out_decision_rows, test_before_and_after_report |
| M2 | window not widened (shuts at 7 h) | test_clock_constants_cannot_drift, test_f1_* (3), test_wait_out_decision_rows, test_at_most_one_extra_build_on_the_15_minute_grid, test_before_and_after_report |
| M3 | the cap applied to pre-7 h builds | test_f1_* (3), test_wait_out_decision_rows, test_at_most_one_extra_build_on_the_15_minute_grid, test_before_and_after_report |
| M3b | a pre-7 h build closes the wait-out window | the same, plus test_v2_grid_before_and_after |
| M4 | status pooled again (feed_status) | test_f2_one_long_game_does_not_hold_back_the_other_early_games, test_per_game_decision_rows, test_feed_status_through_gameclocks_parser |
| M4b | status pooled again (final_windows: one game on → waiting) | test_f2_..., test_per_game_decision_rows |
| M5 | 7 h cron removed (Thu/Sun/Mon night EST) | test_every_night_slot_has_a_wait_out_cron, test_f1_a_feed_that_never_says_complete..., test_f1_a_feed_that_turns_complete_at_6_h_50, test_before_and_after_report |
| M5b | 7 h cron removed (Sat night 01:00) | test_every_night_slot_has_a_wait_out_cron, test_f1_a_feed_that_never_says_complete... |
| M5c | 7 h cron removed (Christmas night) | test_every_night_slot_has_a_wait_out_cron, test_f1_* (2), test_before_and_after_report |
| M6 / M6b / M6c | Sunday 22:53 / 23:23 / EDT 21:53 cron removed | test_sunday_early_has_the_per_game_crons |
| M7 | rebuild at 7 h of a game already seen final | test_f0_a_normal_week_builds_once_per_kickoff, test_wait_out_decision_rows, test_f2_..., test_at_most_one_extra_build_on_the_15_minute_grid |

14 of 14 caught.

## Crons added (all gated, "# final whistle", fast path)
| cron (UTC) | slot | offset from kickoff | SAST |
|---|---|---|---|
| `23 8 * 11,12,1 1,2,5` | Thu night (Fri 01:15), Sun night (Mon 01:20), Mon night (Tue 01:15) | 7 h 08 / 7 h 03 / 7 h 08 | 10:23 |
| `23 7 * 9,10 1,2` | EDT Sun night (00:20), EDT Mon night (00:15) | 7 h 03 / 7 h 08 | 09:23 |
| `23 7 * 9-11 5` | EDT Thu night (00:15; 5 Nov 2027 too) | 7 h 08 | 09:23 |
| `8,23 8 * 12,1 0` | late-season Sat night 01:00 / 01:20 | 7 h 08 / 7 h 03 | 10:08, 10:23 |
| `38 4 26,27 12 *` | Christmas 21:30 and Sat 26 Dec 21:30 | 7 h 08 | 06:38 |
| `38 4 3 1 *` | Sat 2 Jan 21:30 | 7 h 08 | 06:38 |
| `23 8 26 12 *` | Christmas night (Sat 26 Dec 01:15) | 7 h 08 | 10:23 |
| `3 1 * 11,12,1 1` | Sun early 18:00 (EDT 17:00 uses the existing 00:08 Mon cron, 7 h 08) | 7 h 03 | 03:03 |
| `38 4 * 11,12,1 1` | Sun late 21:25 (21:05 has the 04:10 regular build, 7 h 05) | 7 h 13 | 06:38 |
| `8,28 3 * 9,10 1` | EDT Sun late 20:05 / 20:25 | 7 h 03 each | 05:08, 05:28 |
| `53 22 * 11,12,1 0` | R2, Sun early 18:00 | 4 h 53 | 00:53 Mon |
| `23 23 * 11,12,1 0` | R2, Sun early 18:00 | 5 h 23 | 01:23 Mon |
| `53 21 * 9,10 0` | R2, EDT Sun early 17:00 | 4 h 53 | 23:53 |
| `23 22 * 9,10 0` | R2, EDT Sun early 17:00 | 5 h 23 | 00:23 Mon |

- **EDT Sunday copies run Sep and Oct only.** Daylight time ends on the first Sunday of November at 02:00 ET, before
  the games, so every November Sunday is EST in 2026 and 2027.
- **No cron uses minute :10 or the ranks crons' Fri/Sat hours.** `8,23 8 * * 0` is Sunday, while the ranks crons
  run on Fri and Sat.
- **No cron sets both day-of-month and day-of-week.** The simulator asserts this, because cron ORs the two fields.

## Minutes (2026 schedule, Sep 2026 – Jan 2027, 1 minute a gate stop; `test_new_crons_fit_the_minutes`)
| month | board.yml before PR 139 | PR 139 long-game stops | wait-out stops | per-game stops | total |
|---|---|---|---|---|---|
| Sep | 1,817 | 8 | 21 | 8 | 1,854 |
| Oct | 1,902 | 8 | 21 | 8 | 1,939 |
| Nov | 1,890 | 19 | 27 | 10 | **1,946** (worst) |
| Dec | 1,763 | 19 | 32 | 8 | 1,822 |
| Jan | 1,670 | 19 | 32 | 10 | 1,731 |

- **This follow-up adds +29 (Sep, Oct), +37 (Nov), +40 (Dec) and +42 (Jan) gate stops a month.** The project estimate
  was +9 to +20. It is higher because:
  - every night slot needs its own wait-out firing (Mon, Tue and Fri mornings, in EST and EDT copies);
  - Sunday early and late were added, since they fit under 1,975;
  - the R2 crons have EDT copies.
- **The worst month is 1,946, under both 1,975 and 2,000.** Both Sunday wait-out crons were added within that.
- **R2's expected extra fast builds (about 8.5 minutes each):** one per multi-game kickoff whose feed still says some
  game is "not complete" at the first post-4 h cron.
  - **Assumption:** Sleeper's feed turns complete within minutes of the whistle. This is unmeasured. Under it, only a
    game still on at about 4 h 05–4 h 28 triggers one: 0.4% of games run past 4 h, with about 9 early and about 4 late
    games a Sunday, so about 0.04 a Sunday, about 1.5 minutes a month.
  - **Worst case:** the feed always lags past the first post-4 h cron, giving 3 kickoffs a Sunday (early, late 21:05,
    late 21:25), about +112 a month. Nov would then be about 2,058, over 2,000. The repo is public, so minutes are free.
  - Single-game kickoffs are unaffected: per game and pooled are the same there.
- **R1 adds no build on a normal week (F0).** A game whose feed never says complete adds at most one build, at 7 h.

## Checks
- **Diff against 5c185906:** only `scripts/ci_gate.py`, comments in `scripts/gameclock.py`,
  `.github/workflows/board.yml`, `tests/test_ci_gate.py`, `tests/test_team_news.py`, and the registry (4 register
  lines from e4d06f90 plus 2 result lines).
- **Unchanged tests:** `tests/test_gameclock.py` and `tests/test_final_confirmed.py` (incl.
  `test_identity_confirmed_or_missing`) pass with numpy hidden. gameclock.state is unchanged.
- **Full offline gate (`scripts/dev/gate.py --no-numpy`):** 165 modules, 4,102 tests, OK, 0 failed, 89 skipped.
- **Targeted suites, numpy hidden:** `tests.test_ci_gate` 44 OK; `tests.test_team_news`, `tests.test_gameclock` and
  `tests.test_final_confirmed` OK (70 with team_news).

## Open points
- **Sunday early (a) with a 15-minute cron delay is 4 h 38** (bar 4 h 30 at delay 0 holds). A cron at about 22:08 UTC
  (00:08 SAST) would fix it, at +4–5 stops a month.
- **Pending check before the 7 h mark:** past 7 h, only builds since the 7 h mark are checked for "pending", as
  registered. A build started 0–25 minutes before 7 h that hasn't deployed yet can therefore be followed by one more
  build at the 7 h cron. That is bounded and never loops.
  - The simulator deploys in 10 minutes, so the Sunday early 6 h 53 build is on the site by the 7 h 03 cron.
- **Odd games not covered by a wait-out cron:** Wednesday openers, Thanksgiving, Black Friday and the Fri 00:35
  international game (whose 07:23 cron falls at 6 h 48). Week 18's Saturday games are not yet timed in the schedule.
- **`recent_builds` reads the last 20 runs.** On the busiest mornings the 4 h 08 build is still within them at 7 h,
  but that isn't asserted.
- **How fast Sleeper's feed turns "complete" is still unmeasured.** It sets R2's real build count.
