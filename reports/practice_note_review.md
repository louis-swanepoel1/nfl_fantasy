# Review: which day's practice line on the card (commit 93529a3)

Independent review, 7 Dec 2026. Scope: `model.PracticeLines`, `practice_line_day`, `final_report_day`,
`practice_note`, `PRACTICE_LINE_LAG`, `index.html` playerDetail, `tests/smoke.mjs`, `tests/test_page.py`,
`tests/test_practice_note.py`, `board.yml`.

**Verdict: ready after fixes** (two small code fixes and one missing test. None of them changes a number).

## 1. Can it name the wrong day?

The 16-hour lag matches nflverse's schedule. `nflverse-data/workflows.md` says `update_injuries.yaml` runs
on cron `0 7 * 1,2,9,10,11,12 *`, once a day at 07:00 UTC. The cached file's Last-Modified is
`Sun, 06 Dec 2026 07:01:07 GMT`. A 07:00 UTC refresh minus 16 h lands on the previous ET day (10:00 EST or
11:00 EDT). GitHub can start the cron hours late, and a late start still names the right day: any refresh up
to 21:00 UTC maps to the previous ET day. A skipped or failed refresh is also handled, because the day is
read from the file's own Last-Modified time (through the cache's meta). The content and the stamp therefore
move together.

I replayed the cached 2026 file (week 13) with two refresh stamps:
- **Real stamp (Sunday 07:01 UTC):** the notes were "Final report: DNP Friday" for Sunday teams, "Saturday"
  for the Monday-night team and "Wednesday" for the Thursday team. All correct.
- **Old stamp (Friday 07:01 UTC) on final content:** Sunday teams got "Final report: DNP" with no day.
  The guard works.

Cases where it can still be wrong:

- **D1 (medium, wrong day). Off-schedule refresh during the ET report window.** `model.py:1051`. The
  workflow can be started by hand (`gh workflow run update_injuries.yaml`, listed in the same file). Take a
  dispatch on Thursday at 21:30 UTC (16:30 ET). The rule says Thursday, but teams that post their report
  later (West-coast teams post until about 19:00–20:00 ET) still hold Wednesday's line, so the card says
  "DNP Thursday" for a Wednesday line. Any refresh from 15:00 to 20:59 ET is affected.
  - **Fix:** name no day when the refresh's ET time is in that band. Add a test for 21:30 UTC.
- **D2 (low). Final day is fixed by the calendar, so holiday-shifted schedules can be off.**
  `final_report_day`, `model.py:1034`. The rule matches the 2026 schedule:
  - Thursday games, including Thursday 24 Dec and Thursday 31 Dec: Wednesday.
  - Friday 25 Dec (Christmas): Wednesday.
  - Saturday 19 Dec: Thursday.
  - Monday games: Saturday.
  - London and other Sunday-morning games: Friday.

  The open case is Week 16: Sunday 27 Dec teams have their final day on Friday 25 Dec (Christmas Day).
  If a team moves its final report to Thursday, the Wednesday note says "final report Friday" wrongly. The
  line's own day is not mislabelled: once statuses appear, the final branch names no day when the day
  doesn't fit. Thanksgiving works the same way. Watch Week 16 live. No change is needed unless it shows up.
- **D3 (low). Player who changes team mid-week.** `_report_row` (`model.py:994–1001`) matches on gsis
  whatever the team, and `note` uses the row's team (`model.py:1110`). If the old and new teams play on
  different dates, the card shows the old team's kickoff and final day. With duplicate rows, the last one in
  the file wins, which can be the old team's. This is rare after the deadline. The fix is to prefer the row
  whose team is his current team.
- **D4 (wording only).** A Monday line for a Thursday-game team, and a Wednesday line after a Monday-night
  game, are usually estimates. The card says "DNP Monday" as if he practised. This could be left as it is.
- Checked and fine:
  - Bye teams: no kickoff, no day.
  - A Monday-night team before Thursday: outside its window, no day.
  - The file lagging after the final day: no day, and "final report X" is dropped once that day is past.
  - DST: ET handles it.
  - Saturday and Christmas teams on the same date: the same-date rule applies.

## 2. Chance of playing unchanged: confirmed

Nothing outside the display reads `practice_note`. The only readers are `model.py:1681–1689` (the injury
flag text) and `index.html:1288`. The refactor of `_status` (`_report_row` passed in) gives the same values.
The `U.midweek_cleared` set is only read. `with_without` re-runs `M.live` after the main pass, but it
rewrites the same set, so nothing drifts.

## 3. Fast builds, replays, other teams' boards, soft failure

- **Replay** (`injury_source == "nflverse"`): no day is named, and the test covers it. A replay shows
  "Final report: DNP" for Sunday teams even at its Thursday "now". That is point-in-time display only, and
  the chance already read the final file.
- **`FAST_BUILD`:** same injuries fetch and `M.live` path, so the cleared set and refresh time are there.
- **`league_boards`:** `dataclasses.replace` keeps `refreshed`, and each team builds its own `PracticeLines`.
- **D5 (medium, soft failure).** `model.py:1672–1681`. Only the `PracticeLines(...)` constructor is inside
  `try`. The `plines.note(...)` loop is outside it, so if one row raises, `build_board` fails and the owner's
  board fails with it. The code's own comment says "a display line must not take the board down".
  - **Fix:** move the loop into the `try`, or wrap each `note()` call, and add a test that makes `note`
    raise and checks for a warning plus a board.

## 4. Page

- The note sits inside the opened row (`.meta.doubt`), with or without a listing.
- The raw "practice:" text is no longer shown beside it.
- The injury flag (`code "injury"`) is filtered out of the opened row and out of the lineup chips
  (`index.html:1083`, `index.html:1310`), so the note is not repeated.
- No new controls. The longest string, "DNP Thursday, not injury related: not counted; final report
  Friday", wraps.
- Nit: an unlisted player's note uses the in-doubt colour.
- `test_page.test_practice_notes` passes with `REQUIRE_BROWSER=1`, and so does the full suite (55 tests, smoke included).

## 5. Tests and rules

Each rule was broken on a copy of `model.py`, then `tests.test_practice_note` was run:

| Rule broken | Result |
| --- | --- |
| Lag set to 0 | fails |
| Thursday rule | fails |
| Window lower bound | fails |
| Window upper bound | fails |
| Same-date ruling | fails |
| Replay naming a day | fails |
| `today` check | fails |
| Non-injury wording | fails |
| Full-and-unlisted kept quiet | fails |
| **`day >= fin` guard in the final branch** (`model.py:1053`, `return fin`) | **passes: missing test** |
| `cleared → final = False` override (`model.py:1115–1116`) | passes |

- **D6 (low, missing test).** Without the guard, a stale stamp on final content shows "Final report: DNP
  Friday" before Friday. The week-13 replay with the old stamp above hits exactly this case.
  - **Fix:** add a test with a Thursday-07:00 refresh, a final-status file and no day named.
- **The surviving override** is dead code. A cleared line is never on a final team, because
  `midweek_lines` only clears while `report_pending` is true. It is harmless and could be dropped.
- No player-specific code. Etienne appears only in a docstring.
- `CLAUDE.md` Page section: one line on the practice note would fit the "when a rule changes" agreement.

## Re-ran

- `python3 scripts/dev/gate.py --no-numpy`: 84 modules, 2416 tests OK (65 skipped).
- `REQUIRE_BROWSER=1 python -m unittest tests.test_page.Page.test_practice_notes`: OK.
- `REQUIRE_BROWSER=1 python -m unittest tests.test_page`: 55 tests OK (2 skipped), smoke included.
- Mutation runs on a scratch copy (table above).
- Week-13 replay of `PracticeLines` on the cached 2026 file with two refresh stamps.

## Review fixes (7 Dec 2026)

Each fix has a test that fails when the fix is reverted (checked by reverting each one on a copy).

| Item | Fix | Test |
| --- | --- | --- |
| D1 | `practice_line_day` names no day when the refresh's ET hour is in `REPORT_WINDOW_ET` (15:00–20:59), for both mid-week and final lines (`model.py:1035`, `:1059`). | `test_refresh_during_report_window_names_no_day` (Thursday 21:30 UTC) |
| D3 | `_report_row` prefers the row for his current team when the file has more than one, else the file's last row (`model.py:994`). | `ReportRowTest.test_current_team_row_wins` (two rows, both orders) |
| D4 | nflverse's `practice_status` never marks an estimate: across 2020–26 the only values are Full, Limited, Did Not Participate, blank, and one "Note" in 2024. So a Thursday team's Monday line names no day (`model.py:1063`). Its Tuesday line is still named. The Wednesday line after a Monday-night game is left as it is (D2's watch list). | `test_thursday_team_monday_line_names_no_day` |
| D5 | The `plines.note()` loop sits inside the `try`. A raising row adds "Practice-line days unavailable" to `warnings` and the board builds (`model.py:1680–1691`). | `BoardPracticeNoteTest.test_note_failure_is_soft` (`note` patched to raise) |
| D6 | No code change. Test for the `day >= fin` guard (`model.py:1066`). | `test_stale_refresh_on_final_file_names_no_day` (Thursday 07:00 UTC, file with game statuses) |
| Dead code | The `cleared → final = False` override is gone (`model.py:1127`). | n/a (dead code) |
| Nit | An unlisted player who isn't in doubt gets his note in a neutral `.meta.prac` line, not `.meta.doubt` (`index.html:1299`). The smoke test reads either line and fails if such a note takes the in-doubt line (`tests/smoke.mjs:719`, `:806`). | `test_page.test_unlisted_practice_note_is_neutral` (deliberate break) |
