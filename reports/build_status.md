# Build status: independent check and the 28 Dec replay

Registration: `reports/registry/build_status.jsonl`, variant `build_due_status` (registered 29 Dec 2026 00:00 SAST at 3694f317). Branch `claude/build-status`, checked at da06059e. Every time below is SAST.

**Miss size (MAE) and pick-right on close pairs: unchanged, pooled and in each season 2021, 2022, 2023, 2024, 2025 and 2026 (2026 is one season among them).** This is proved, not scored: the change writes a build time and a page line and touches no model number. Two builds from the same saved inputs, before (3694f317) and after, give 18 of 18 output files equal once `build_due_utc` is removed. `protocol.verdict` with `protocol.season_check` on the zero comparison: adopt, path sound, 6 of 6 seasons tied, no season blocked. No arm refits anything, so no seeds.

## Verdict

| Bar | Result | Evidence |
|---|---|---|
| B1 build-due tests | Pass, with one stated difference | `tests.test_build_due` + `tests.test_ci_gate`: 66 tests OK with numpy and without. On origin/main's code `tests.test_build_due` errors (no `scripts/build_due.py`). My mutations: 7 of 7 caught (below). The registered Monday-night order (team-news cron, final-whistle cron, then Tuesday 06:10) is not what the schedule does: Tuesday's 06:10 regular cron fires before the 07:23 final-whistle cron. The test asserts the real order (`tests/test_build_due.py:98`). |
| B2 page tests | Pass after the PM fix (was: fail as a bar, the cut-offs were not pinned) | `test_build_status` passes here and fails on origin/main's `index.html` (7 of 7 cases: the old warning on This week, Waivers, Start/Sit and Wrap, no status line). The check found three of four one-hour moves of a cut-off passing every test; the PM review added cases at due + 1.5 h, + 5.5 h and + 6.5 h and the three moves as break cases (see "PM review" below). Colours, words, contrast, length and sideways scroll all hold where tested. |
| B3 board identity | Pass | Rebuilt by me, all 12 teams, clock frozen at Sat 26 Dec 15:45: 18 of 18 files equal without `build_due_utc`; `boards.py diff --ignore build_due_utc`: 12 of 12 identical. Owner's board, `boards/11.json` and the ledger board: due Sat 26 Dec 18:10. The other 11: Sun 27 Dec 06:10. |
| B4 pr_ready | See the three lines at the end | |

Full `tests.test_page`: 122 tests OK with numpy (2 skipped, 2214 s) and 122 OK without (2 skipped, 2313 s). It is not in the gate list, so `pr_ready.py` does not run it.

## Findings

**Blocking** (finding 1 was fixed in the PM review, below)

1. **The two cut-offs can move by an hour and no test fails** (`tests/test_page.py:3297-3299`, `tests/smoke.mjs:330`). The cases sit at due + 0.5 h, + 3 h and + 8 h only. `BUILD_OK_H` 1 → 2, `BUILD_FAR_H` 6 → 7 and 6 → 5 all pass `test_build_status`; only 1 → 0 fails. The builders' own break test moves them much further (0.25, 4, 2, 10). Fix: add cases at due + 1.5 h (orange), + 5.5 h (orange) and + 6.5 h (red).

**Not blocking**

2. `scripts/build_due.py:37` `REGULAR_PREFIX = "10 "` repeats `board.yml` line 246 (`!startsWith(github.event.schedule, '10 ')`) and no test keeps the two in step. `OTHERS_CRONS` has such a test. No constant or rule of `ci_gate.py` is copied: the 90 minutes, `GAME_LENGTH` and the windows appear only in the docstring.
3. The orange line wraps to two lines at 390 px ("... 23:00" / "SAST"). Readable; the red line fits on one.
4. Reading the real clock instead of `nowMs()` passes every test; `nowMs` is `Date.now`, so today there is nothing to tell apart.
5. A board reaches the page 35 to 49 minutes after its build time (the deploy follows the tests and other teams' boards), and GitHub starts the regular crons hours late (below). The 1 hour of green after the due time is mostly used up before a punctual build could show.

**Scope and one rule, one place: clean.** `index.html` has one staleness rule for the owner's board (`buildStatus`); the other-team notice (`OTHER_STALE_H`), `#alerts`, `#build-warnings` and the header's "Updated" line are unchanged in the diff. No function that computes or shows points, totals, scores or odds is touched; no switch, params or `data/models` file; `scripts/model.py` gains only the stamp call (8 lines, own try/except). `git merge-tree` against origin/main: clean. Against the local `claude/one-source-totals` (9772f702; there is no such branch on origin): clean.

## Mutations (mine, through `scripts/dev/mutate.py`)

| Mutation | Result |
|---|---|
| `build_due` ignores the gate's answer | caught (`Final.test_game_final_is_next`) |
| a ranks cron counts as a build | caught (`Ranks`) |
| a ranks cron goes through the kickoff gate | caught (`Ranks`) |
| crons read in SAST, not UTC | caught (`Crons.test_cron_semantics`) |
| another team's board counts every cron | caught (`Others`) |
| a firing 30 min before the build counts | caught (`MondayNight`) |
| other teams' boards stamped with the owner's crons | caught (`Boards`) |
| `BUILD_OK_H` 1 → 0 | caught |
| `BUILD_OK_H` 1 → 2 | **survives** |
| `BUILD_FAR_H` 6 → 7 | **survives** |
| `BUILD_FAR_H` 6 → 5 | **survives** |
| a missing or garbage field reads orange | caught |
| status line below the first card | caught |
| real clock instead of `nowMs()` | survives (finding 4) |

10 of 14 caught; 3 of the 4 survivors are the blocking finding.

## Page review

All 12 built boards, rendered with origin/main's page and this branch's, clock moved in the browser (the board was built Sat 26 Dec 15:45):

| Clock | Before: main-page alerts | After: main-page alerts | After: first line of How this works |
|---|---|---|---|
| Sat 16:45, all 12 | none | none | "Up to date" |
| Sat 19:45, owner | none | none | "A little behind: last update Sat, 26 Dec, 15:45 SAST" |
| Sat 19:45, other 11 | none | none | "Up to date" |
| Sun 02:00, owner | "Built 10h ago: the update may have failed." | none | "Far behind: last update Sat, 26 Dec, 15:45 SAST" |
| Sun 02:00, other 11 | none | none | "Up to date" |
| Mon 02:00, owner | "Built 34h ago: the update may have failed." | none | "Far behind: last update Sat, 26 Dec, 15:45 SAST" |
| Mon 02:00, team 4 (stale) | "This board is 1 day old ..." | the same notice, unchanged | "Far behind: last update Sat, 26 Dec, 15:45 SAST" |

Before, How this works opened with "How this works Every number on the page ..." in every case. The header's "Updated Sat 26 Dec 15:45" is the same before and after. No JavaScript error on any board. Field missing, garbage, a due time ahead on a 20-hour-old board and no readable build time are covered by `test_build_status` (red, red, green, "Far behind: build time unknown").

Contrast, recomputed from the colours the browser reports (words and dot share one colour on the tone's background; bars 4.5:1 words, 3:1 dot): light green 5.70, orange 5.57, red 5.75; dark green 8.44, orange 8.16, red 6.84. Longest line 52 characters; no sideways scroll. The six screenshots exist and the words read clearly in each.

## Replay: 27 to 29 Dec 2026 (reported, not a bar; nothing was tuned to it)

From the real run list. A run counts as a build when its build job succeeded. Build time = the start of the "Build data/board.json" step (the live board's `generated_at` matches it to the second for the latest run). "On the page" = the deploy job's end. Week 16 kickoffs from the live board's clock.

| Built | On the page | Started by | Next build due (new rule) |
|---|---|---|---|
| Sun 27 13:11 | 13:59 | regular cron (06:10's, started 13:04) | Sun 27 18:38 |
| Sun 27 18:54 | 19:35 | manual | Sun 27 22:08 |
| Sun 27 22:18 | 22:53 | manual | Mon 28 00:08 |
| Mon 28 00:04 | 00:45 | merge to main | Mon 28 01:58 |
| Mon 28 01:49 | 02:32 | gated cron | Mon 28 01:58 |
| Mon 28 02:39 | 03:17 | manual | Mon 28 03:33 |
| Mon 28 03:24 | 04:00 | gated cron | Mon 28 03:33 |
| Mon 28 04:10 | 04:47 | gated cron | Mon 28 06:10 |
| Mon 28 08:10 | 08:48 | gated cron | Mon 28 18:10 |
| Mon 28 12:28 | 13:17 | merge to main | Mon 28 18:10 |
| Mon 28 13:39 | 14:26 | merge to main | Mon 28 18:10 |
| Mon 28 15:03 | 15:49 | regular cron (06:10's, started 14:56) | Mon 28 18:10 |
| Tue 29 02:08 | 02:46 | manual | Tue 29 06:10 |
| Tue 29 02:50 | 03:26 | regular cron (Monday 18:10's, started 02:35) | Tue 29 06:10 |

Which cron started a scheduled run is inferred: only regular crons skip the gate job. Gate-only runs (no build) on Mon 28: 04:14 (cancelled), 04:25, 04:54, 06:50, 09:49, 10:45, 11:58, 12:34, 15:38 (ended 15:50), 16:45, 18:25, 19:12, 21:14. The registration's list matches, except that its "13:49 UTC" run started at 13:38 UTC.

Colour on the owner's page through Monday 28 Dec:

| From | To | New status | Old main-page warning |
|---|---|---|---|
| Mon 00:00 | 02:58 | green | none |
| 02:59 | 03:17 | orange | none |
| 03:18 | 04:33 | green | none |
| 04:34 | 04:47 | orange | none |
| 04:48 | 07:10 | green | none |
| 07:11 | 08:48 | orange | none |
| 08:49 | 19:10 | green | none |
| 19:11 | 23:03 | orange | none |
| 23:04 | Tue 00:10 | orange | "Built 8h ago: the update may have failed." |
| Tue 00:11 | 02:46 | **red** | "Built 9h ago ..." rising to 12h |
| Tue 02:47 | onward | green | none |

Hour by hour it is the same table: green on every hour from 09:00 to 19:00, orange at 20:00, 21:00, 22:00 and 23:00, orange at Tue 00:00, red at 01:00 and 02:00.

**The owner's "like today where no build was needed, it should show green" does not hold.** The old warning appeared at 23:04 on Monday; at that moment the new line would read "A little behind: last update Mon, 28 Dec, 15:03 SAST", and "Far behind" from 00:11. The cause: Monday's 18:10 regular cron is on the schedule, and GitHub started it at 02:35 on Tuesday, 8 h 25 late. The two 06:10 crons before it started 6 h 54 and 8 h 46 late. The three short orange spells before 09:00 are game-night windows where the next build reached the page more than an hour after its due time (the last one is Monday's 06:10 cron, covered by the 08:10 gated build).

Under the alternative (only the daily 06:10 regular cron counts, plus the gated crons), the same day is green from 08:49 on Monday to the end of the replay: the next due time would have been the Monday-night team-news cron at 01:53 on Tuesday, and a build reached the page at 02:46. The three early-morning orange spells stay.

## PM review (29 Dec 2026)

Verdict for the project: **inconclusive, waiting on one owner answer.** Miss size and pick-right are unchanged (board identity, `protocol.verdict` path sound, 6 of 6 seasons tied, no seeds). Bars B1 to B4 now hold. The rule as built does not show green through the owner's own example day, so it should not merge until he picks (a) or (b) below.

The fresh checker's two gaps:

1. **Cut-offs not pinned: closed.** `tests/test_page.py` `test_build_status` gains cases at due + 1.5 h (orange), + 5.5 h (orange) and + 6.5 h (red); `test_build_status_breaks` gains `BUILD_OK_H` 1 → 2, `BUILD_FAR_H` 6 → 5 and 6 → 7, each of which must fail the smoke test. Both tests pass with numpy and without (2 tests, about 31 s each mode). Blocking finding 1 above is fixed by this.
2. **The owner's example day is not green: open.** The checker is right and the replay above says the same. On Mon 28 Dec the line would be orange from 19:11 SAST and red from 00:11 to 02:46 SAST on Tuesday, because GitHub started Monday's 18:10 SAST regular cron 8 h 25 late and the rule counts every regular cron as due. No line in `reports/owner_decisions.jsonl` (worktree or origin/main) covers it. I did not change the rule: which crons count as "behind" is the owner's call, and option (b) hides a regular build that really did not run.

Switches: none touched. The only new constants are the page's display cut-offs `BUILD_OK_H = 1` and `BUILD_FAR_H = 6` (chief of staff's choice under the owner's 27 Dec 2026 "Display gates: Keep as shown (Recommended)"). `data/blend_switch.json`, `data/own_switch.json`, params and `scripts/ci_gate.py` are as on origin/main.

No step ran on Opus.

## Open questions for the owner

1. **Is a late regular build "behind"?** On 28 Dec the new line would have been orange from 19:11 and red from 00:11, where you expected green. Options: (a) a missed regular cron counts as behind, as built; (b) regular crons other than the daily 06:10 never count, which shows green for that whole evening.
2. The cut-offs (green to 1 h after the due time, orange to 6 h) are the chief of staff's choice, yours to change. With builds reaching the page 35 to 49 minutes after they start and GitHub starting crons late, 1 h turns orange on most game nights for a few minutes.
3. The registered Monday-night order was wrong about the schedule (Tuesday's 06:10 regular cron comes before the 07:23 final-whistle cron). The code follows the schedule; nothing to decide unless you want the final-whistle cron earlier.

## pr_ready

Run on this tree with the report in place (full list):

```
gate: PASS | numpy: Ran 4514 tests in 500.908s OK (skipped=3) | no numpy: Ran 4514 tests in 463.881s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## Round 2: regular rule and grace (29 Dec 2026)

Registered first: `reports/registry/build_status.jsonl`, primary `build_status_r2` (commit 25f6035e), parts G, R, W, F. This section covers R and G (task r2-t1); W and the registry result follow.

### R: the regular-cron rule is read from board.yml

`build_due.REGULAR_PREFIX = "10 "` repeated board.yml's gate condition. It is gone: `build_due.regular_prefix(text)` reads the prefix from `startsWith(github.event.schedule, '<prefix>')` in the workflow text `build_due` already loads, and `counts()` takes it as an argument (no module copy, no default). A workflow without that condition, or with two that disagree, is unreadable: `build_due` returns None and appends the plain "Build schedule unreadable ..." warning, never a guess.

New tests (`tests/test_build_due.py`, class `RegularRule`): the real condition reads `'10 '` and all 5 minute-10 crons start with it; pointing the condition at `'23 '` while the crons stay moves Tuesday 15 Dec 07:00 SAST's due time from 18:10 to 10:23 SAST (the `23 8 ...` cron); removing the condition gives None plus the warning. The synthetic workflow gained the gate line. Identity: every pre-existing case passes unchanged, and a replay of 11,520 cases (14 days from 13 Dec, every 7 minutes, owner and other boards, with and without games) gives the same due time as at 0bad3cf2 in all of them.

Mutations, each caught and restored: hard-coding `"10 "` in `counts()` fails `test_the_due_time_follows_the_file`; returning `'10 '` when no condition is found fails `test_no_condition_is_unreadable`.

### G: delivery times measured; the guard holds the grace at 1 h

`scripts/dev/build_lag.py` (gh api REST, responses cached; offline tests in `tests/test_dev_tools.py` class `BuildLag`). Scheduled board.yml runs created 15 Dec to 29 Dec 2026 whose deploy succeeded: run starts 15 Dec 14:35 SAST to 29 Dec 02:35 SAST. d = run start - regular cron firing, D = deploy finish - run start, lag = d + D. Minutes, nearest-rank percentiles:

| group | n | p50 | p90 | max |
|---|---|---|---|---|
| all regular, d | 35 | 313 | 505 | 667 |
| all regular, D | 35 | 43 | 62 | 66 |
| all regular, lag | 35 | 379 | 535 | 707 |
| of which rebuild other teams, lag | 22 | 427 | 535 | 707 |
| on-time regular (d <= 60), d | 2 | 1 | 13 | 13 |
| on-time regular, D | 2 | 37 | 42 | 42 |
| on-time regular, lag | 2 | 39 | 55 | 55 |
| of which rebuild other teams | 0 | - | - | - |
| gated runs that built, D | 8 | 45 | 87 | 87 |

Late regular runs left out of the rule: 33 of 35, d = 64, 115, 118, 159, 172, 177, 181, 189, 196, 210, 214, 257, 259, 304, 307, 313, 348, 351, 378, 404, 406, 411, 414, 431, 432, 432, 437, 452, 484, 505, 505, 527, 667 minutes. Regular runs with lag over 1 h: 33; over 6 h: 18.

Rule (registered): the largest on-time lag rounded up to 0.25 h = **1.0 h**, with 0 on-time runs orange at it. **Guard: only 2 on-time regular runs (< 10), so BUILD_OK_H stays 1** and step 3 (page, smoke test, page rules, page tests) did not run. BUILD_FAR_H stays 6. Bar G's "0 on-time runs orange" holds at 1 h on the 2 runs measured, but the registered sample size does not, so the bar is not met as registered.

Diagnostics (reported, never adoptable): `build_status_r2_p95` = 9.75 h (95th percentile of lag over all 35 regular runs); `build_status_r2_keep_1h` = 0 of 2 on-time runs read orange at 1 h.

What it means: GitHub starts this repo's scheduled regular runs a median 5 h 13 after their cron time (the run's own `created_at`, so the delay is GitHub's scheduler, not the build). Once started, a board is live 43 minutes later (p50; p90 62). Under the owner's 29 Dec rule (a late regular build counts as behind), the line is orange after most regular cron times and red after about half of them (18 of 35 reached the page more than 6 h after their cron time). A larger grace cannot fix that without hiding real lateness; the numbers go to the PM. The comment's last sentence in index.html ("A missing or unreadable field reads red") already agrees with the code.

### W: one-line words (task r2-t2)

What changed since round 1, and why (chief of staff, 29 Dec 2026, and the owner's answer the same day):

- Owner, 29 Dec 2026 ("Yes, count it (Recommended)"): a late regular build counts as behind; the logic is kept as built.
- 1, words wrap: the orange line wrapped to two lines at 390 px. The words are now "<state> · <build time> SAST"; every state fits one line at 360 and 390 px (below).
- 2, `REGULAR_PREFIX` repeated board.yml: gone, read from board.yml's gate condition (part R above).
- 3, the grace: measured (part G above). Only 2 of 35 regular runs were on time, under the registered 10, so the guard keeps `BUILD_OK_H` at 1 h. That is the value on the page; the owner can overrule it (display gates are his call, 27 Dec 2026). `BUILD_FAR_H` stays 6 h.
- 4, the full `tests.test_page` re-run in both modes after the last code commit (below).
- 5, origin/main merged: twice, as main moved during the round. First c9c39aa9 (PR #164), clean, merge commit 83a6210b. Then 27f92b9b (PR #165, `claude/one-source-totals`), merge commit 728cb3d6. That merge had conflicts only in `scripts/dev/README.md` and `tests/test_dev_tools.py`, where both sides added a section; both were kept. `index.html` merged without conflict. `git diff origin/main -- index.html` shows only the build-status lines (the `.bstatus` CSS, the removed 8-hour warning, `buildStatus`, its call in `renderAbout`). The totals and score code is untouched.

The words, before (round 1) and after. The time is what `when()` prints in SAST; the longest is a Wednesday in September:

| state | before | after |
|---|---|---|
| green | Up to date | Up to date |
| orange | A little behind: last update Wed, 16 Sept, 23:59 SAST | A little behind · Wed, 16 Sept, 23:59 SAST |
| red | Far behind: last update Wed, 16 Sept, 23:59 SAST | Far behind · Wed, 16 Sept, 23:59 SAST |
| red, no build time | Far behind: build time unknown | Far behind · build time unknown |

Proof of one line, from the smoke test's own measurements: font 13px, light and dark, one line box at both widths. Space left over at 360 px: orange longest 23 px, red longest 43 px, red with no time 84 px, green 221 px. At 390 px each has 30 px more. The round-1 orange and red words measure 2 lines (52.4 px against one line's 34.2 px) at both 360 and 390 px.

The check: `buildStatusCheck` in `tests/smoke.mjs` counts the text's line boxes and compares the box's height with line-height plus padding. It also checks the 13px font. `buildStatusFlow` runs the check at 360x640 and 390x664 in both themes. `test_build_status` adds the longest time for orange and red. The no-time red case was already there. `test_build_status_breaks` puts the round-1 words back with the words pattern switched off (`bsWordsAny`), so only the one-line check can catch it. It fails with "taller than one line" for both orange and red.

### F: finish

Full `tests.test_page` after the last code commit, the 728cb3d6 merge: with numpy, Ran 130 tests in 2641 s, OK (skipped=2). With numpy hidden, Ran 130 tests in 2490 s, OK (skipped=2). Before the merges, at d7cc068c, it was 122 tests, OK in both modes. `test_build_status` and `test_build_status_breaks` also pass on their own in both modes.

Result, recorded in `reports/registry/build_status.jsonl`:

| bar | result |
|---|---|
| R | pass |
| W | pass |
| F | pass |
| G | not met as registered: the guard held, so `BUILD_OK_H` stays 1 h |

MAE and pick-right on close pairs are unchanged by construction, pooled and in each season 2021-2026 (2026 one among them). This is proved by identity, not scored. `protocol.verdict` with `protocol.season_check` on the zero comparison gives path sound, adopt, season_block []. Nothing refits, so there are no seeds.

Open for the owner: the green grace stays 1 h, and `BUILD_FAR_H` stays 6 h. Both are his to overrule. GitHub starts regular crons a median 5 h 13 min late, so under his 29 Dec rule the line will often read orange or red after a regular cron time (part G).

`scripts/dev/pr_ready.py` at 9357b109, the last commit before this paragraph and the run record:

    gate: PASS | numpy: Ran 4601 tests in 663.915s OK (skipped=3) | no numpy: Ran 4601 tests in 571.824s OK (skipped=104)
    docs: PASS | missing lines and tokens: 0
    merge: PASS | no conflicts with origin/main
