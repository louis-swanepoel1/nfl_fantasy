# Week timing J8 built (8 Dec 2026): the page shows the right thing for the time of week

Job J8 (with J9's tests folded in) of `reports/week_timing_audit.md`. Files: `index.html`, `scripts/wrap_live.py` (the one `scripts/` file allowed), `tests/smoke.mjs`, new `tests/smoke_timing.mjs`, `tests/timing_fixture.py`, `tests/test_week_timing_page.py`, `tests/test_wrap_live.py`, `.github/workflows/board.yml` (the new test joins the browser gate).

## 1. One clock on the page
- `setClock(b)` reads `board.clock` (`kickoffs`, `game_length_h`, `built`); `nowMs()` is the only place `Date.now()` is read.
- `gameState(x)` takes a kickoff (ISO or ms), a team code, or a row with `kickoff_utc`/`team`: `"to come" | "live" | "final"`, `null` with no game. `kickedOff`, `playedP` (build flags `locked`/`game_state`, or the clock) and `finalP` are built on it. The matchup, K/DEF rows, drops, spikes, suggestions and the Wrap's "so far" all ask these; the only other time compares are expiries (`expires_utc`, `ends_utc`), which are timestamps, not games.
- **Choice: the build is the authority on games that kicked off before it.** A row it did not flag (`locked`/`game_state`) was still to come at build time; the clock decides for games after the build, and moves a flagged row from live to final. This is the old page rule (a kickoff after the build) kept as a rule, and it matters for tests: nearly every fixture board is stamped "now" with October kickoffs. Real builds never contradict it.

## 2. D2
A played row's chip is `Final` by `finalP` (build says final, or kickoff + `game_length_h` has passed), else `Live`. A played row with no `actual_pts` shows `–`, never `exp_pts`; an unscored played starter counts 0 in the Starters total (never his projection). Applies to every board, other teams' included, since it reads only the board and the clock. The Wrap's "Week N so far" uses the same `finalP`.

## 3. D4 suggestions
`renderSuggestions` hides an item only when its `expires_utc` has passed; null never hides; the guess from `players` is gone. After expiry an item with `after_kickoff` shows those words, else it goes. A board from before the field falls back to `kickoff_utc`. An expiry at or before the build is the build's own and is not applied (same authority rule). The "keeper stash" (null expiry, drop kicked off) now stays.

## 4. D3 matchup
**Choice: the hero follows the state, and on a stale board says "as of <build time>".** `matchStates(b)`: the build's state (its matchup suggestion's `matchup_state`, else its flags on my starters and the odds) and the state now (a kickoff after the build moves it to live, on either side through `matchup.opponent_starters` + `clock.kickoffs`; the last game + `game_length_h` moves it to over).
- projected: as before ("Favoured"/"Underdog").
- live: "Live"; decided: "As good as won/lost" (only when the build knew it); a board older than the games: "As of Fri 09:14", the ring and bars kept as that moment's odds, no "Favoured".
- over: a result hero (no odds, no bars): "Won"/"Lost" when the build itself saw it over at 98%+/2%-, else "Week over", "The final score is in Sleeper".

## 5. Waivers (D1, D5, D6, D8)
- K/DEF rows: the matchup is the week the numbers count from (`opp_week`). This week's opponent shows only while his game is to come (by `availability.kickoff_utc` and the team's clock kickoff); next week's shows as "vs CCC · Wk 6"; a played game's opponent and the DEF card's QB are not shown. The card's QB shows only when `def_card_week` equals the row's week.
- "Yours: K/DEF" and drop candidates: after his game (the build's `this_week_played` or the clock) the number is "Wk 14 9.1" from `value_from_week`/`value_from`, never "this wk"; with no such number on an old board, nothing.
- Held: hidden once `ends_utc` has passed.

## 6. D7
The gamble's "This week" tile is replaced by "From Week N" with `value_from` once played (build flag or clock); with neither, two tiles.

## 7. D9
`weeks[0]` may be next week; the first row shows `note` when `partial`. `skipped` is shown nowhere (cut: the grid starts where it starts).

## 8. D10
`playerDetail` prints the adjustment chips, QB-vs-defense and DEF card only for a row not yet played, so an old board that still has them prints nothing for a played row. No empty frame.

## 9. Wrap
- (a) `scripts/wrap_live.py` uses `gameclock` (4 h): `GAME_LENGTH` is gone, `state()` is `GC.state` (renamed "upcoming" to "to come"), `SETTLE = GC.GAME_LENGTH`, the median block's "left" count uses `GC.GAME_LENGTH`. Tests `OneClock` in `tests/test_wrap_live.py` (3). Break (3 h 30 as final) fails 1.
- (b) With `wrap.live` present, the wrap tab's suggestion kinds `wrap_bench` and `wrap_lesson` (about the finished earlier week) are hidden by the page. **No build key needed**: items carry `kind`. A stricter build-side fix would be for `suggestions.py` to omit them while `wrap.live` is set. Not edited.
- The Wrap live block is left as built: it has its own `as_of` line and says "Scores as of ..." on an old board.

## Build keys found missing
None needed. Worth a look: `matchup_state` is only on the matchup suggestion, which the three-item cap can drop; the page falls back to the build's flags. Publishing it on `board.matchup` would remove the guess.

## Tests
- `tests/timing_fixture.py`: the audit's moments on one fixture. The opponent's QB's game (EEE) is before mine, my early games AAA/BBB, Monday night CCC/DDD; two boards, "pre" (built Fri) and "live" (built mid-slate, one starter with no score yet). Every kind of line: lineup, bench, a drop, a gamble, a hold, K/DEF rows for this week and next with DEF cards, a wrap in the week-under-way shape, and suggestions of every expiry kind.
- `tests/smoke_timing.mjs` (run by `smoke.mjs` with `expect.timing`): the page read at six moments with `Date.now` injected: before the first kickoff, opponent played and mine not, mid-slate, a stale board read after Sunday, after the last game, after the roll. Defect classes: a played player with start/sit/injury/"this week"/Live-with-projection wording; a hidden non-expiring suggestion or a shown expired one; forecast wording on a finished matchup; last week's wrap line over a live week; a K/DEF row naming a played game or its QB; "Wk N.N" in Yours and "this wk" on a drop; a gamble's "This week" tile; a hold past its game.
- `tests/test_week_timing_page.py`: the two boards at their moments, and 14 deliberate breaks of page rules (one per rule): each fails, for the stated reason (checked by message).
- `tests/smoke.mjs`: `shownSugg` follows the new expiry rule.

Gate: `python3 scripts/dev/gate.py --no-numpy`: 93 modules, 2682 tests, OK (67 skipped). `tests.test_page` (browser, 69 tests) ran in full once: 5 failures, all old tests written for the retired rules (the players guess, a projection as a score, the old break strings); updated and re-run green individually. `tests.test_week_timing_page` green (2 flows + 14 breaks, each failing for its stated reason).

## Screenshots
390×844, scale 2, dark, "after the last game" on the fixture: `/tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad/timing_page/m5_after_last_game_week.png` and `..._waivers.png`.
