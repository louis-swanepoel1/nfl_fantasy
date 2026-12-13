# Week clock: the review's follow-ups (13 Dec 2026)

Source: `reports/week_timing_review.md` (M2, L1, L3, L4, L5, "One clock: survivors") and the BACKLOG line "Left by the review". Each item is its own commit, with an offline test that fails when the rule is broken (checked by reverting the code or by a deliberate page break).

## M2. Coming weeks keeps the week while an open spot can still be filled
- `coming.week_state` now counts the starting spots (league `roster_positions`, else `board.lineup`) against the starters who have a game. An empty spot or a starter on bye is `open` while any game of the week is still to come (`board.clock.kickoffs`, else my players' kickoffs). The week is not `locked` while one is open.
- The partial note says why: "Every starter with a game has played; a player from a later game can still fill an empty spot".
- Test: `tests/test_week_timing_j467.py` `test_an_open_spot_keeps_the_week_while_a_game_is_to_come` (an empty spot, then a starter on bye, then no game left: locked). Removing the rule fails it.

## L1. `matchup_state` on `board.matchup`
- `model.build_board` writes `board.matchup.matchup_state` right after the suggestions, from `suggestions.matchup_state` (the function the matchup suggestion uses).
- The page's `matchStates` reads it first; older boards fall back to the suggestion's word, then to the guess.
- Tests: `tests/test_timing_model.py` `test_matchup_carries_its_state` (built through the live path at three moments); `tests/test_week_timing_page.py` `test_the_hero_reads_the_published_matchup_state` (built after the opponent's early game, the matchup suggestion cut: the hero says "Live", not "Favoured"; the page without the read fails).

## L3. One clock reading a build
- The five `inp.now or datetime.now(...)` reads in `model.build_board` now use `now_`, read once at the top.
- Test: `tests/test_timing_model.py` `OneClockPerBuild` (with `inp.now` unset, a fake wall clock that moves a second each read is read exactly once; before, twice on the fixture).

## L4. A later-week bye says its week
- A K/DEF row with no opponent in the week he counts from reads "bye Wk 15", not a bare "bye" (`index.html`, `kd`'s `oppTxt`).
- Test: the timing fixture gains a "Bye Kicker"/"Bye Defense" row; `tests/smoke_timing.mjs` fails a later bye without "bye Wk N"; the break "a later bye without its week" is caught.

## L5. Repeats removed, decisions kept
- **Decided matchup:** `suggestions.week_matchup` returns nothing when the state is "decided". The hero already says "As good as won/lost" with the odds, and the state is on `board.matchup` (L1). `test_decided_when_the_odds_are_past_98` now checks the state and the absence.
- **K/DEF rest of season:** when every row counts from the same later week, the heading reads "Rest of season · from Wk 14" and the rows drop "· Wk 14". A row from another week keeps its own (the "pre" fixture board checks that path). The smoke check accepts the heading and fails a row that repeats the shared week; breaks "every K/DEF row repeats the week they share" and "the shared week is said nowhere" are caught.
- **Drop row:** after his game, "0.1/wk from W14" already gives the week, so "· Wk 14 8.6" is dropped when `cost_wk` is shown (still shown when it isn't). The smoke check fails two week labels on a drop row (byes aside); the break is caught.

## Survivors
- `build_board.wrap_week` and `wrap_live.frozen_week` use `gameclock.kicked_off` / `game_over`, so they turn at the same instant as `roll_week` (they were strict, one instant late).
- `trades.LATE_HOURS` is `GAME_LENGTH` in hours (was 3.5): the deadline suggestion now expires at the clock's "final".
- `scripts/dev/timing_audit/scan.py` reads `GAME_HOURS` from `gameclock.GAME_LENGTH`.
- Test: `tests/test_gameclock.py` `Survivors` (the edge instant against `roll_week`, a patched `GAME_LENGTH`, the deadline and the scanner's constant). Reverting the scripts fails both tests.

## Not done here
- Hand-written `ko <= now` in `waivers.py`, `suggestions.py`, `ledger.py` (tidy-up only; same instant as `gameclock.kicked_off`) and the live ranges' width stay in the BACKLOG line.

## Test runs
- `python3 scripts/dev/gate.py --no-numpy`: 96 modules, 2787 tests, OK (69 skipped).
- `python3 -m unittest tests.test_page tests.test_week_timing_page`: 79 tests, OK (2 skipped). No tracked data file was rewritten.
