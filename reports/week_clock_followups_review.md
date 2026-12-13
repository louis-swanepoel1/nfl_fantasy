# Review: week clock follow-ups (13 Dec 2026)

Branch `claude/clock-followups` (9 commits on origin/main), builder's report `reports/week_clock_followups.md`, source `reports/week_timing_review.md`.

**Verdict: approve.** Every item does what the review asked. The fixes are general, and I found no other change in behaviour. I made no code changes.

## Per item
- **M2** (`scripts/coming.py:179-185`): a starting spot that is empty or has a starter on bye keeps the week open while any game of the week is still to come. Once no game is left, the week is locked as before. No other caller reads `week_state`.
- **L1** (`scripts/model.py:2109`): `board.matchup.matchup_state` is written after `board.clock` and the suggestions, through the same `_now(b)`. Other teams' boards go through `model.build_board` (`league_boards.py:35`), so they get it too. The page reads it first (`index.html:1222`).
- **L3**: no `datetime.now` is left in `build_board` apart from `now_` (`model.py:1539`).
- **L4/L5** (`index.html` K/DEF `oppTxt`, the `pivWk` heading, the drop row): done. `suggestions.week_matchup` returns nothing when the state is "decided".
  - Nothing else read that suggestion. `stakes`, `waivers_none` ("No moves needed") and the swing item read `win_prob` directly. The ledger stores only its listed `matchup` keys. The Wrap and league odds don't use suggestions.
  - The hero still shows "As good as won/lost" from `matchup_state`.
- **Survivors**: `wrap_week` and `frozen_week` now use `gameclock`. `trades.LATE_HOURS` and `scan.GAME_HOURS` derive from `GAME_LENGTH`. No test or page text depended on 3.5 h.

## Findings
**Low**
- **M2 over-approximates** (`coming.py:183`): "a game still to come" is any game of the week. It doesn't check that a player who fits the open slot actually plays later, on my bench or as a free add. Example: a DEF on bye on Sunday night, when only a MNF team is left and that defense is rostered.
  - The week then stays open with "a player from a later game can still fill an empty spot".
  - I accept this. The same row still says what is missing ("Need 1 DEF: … (bye)"), and keeping a week that might be helped is the safer error. Dropping it would hide the need.
  - The note says "empty spot" for a bye starter too. That is loose wording but understood.
  - A tighter rule would check eligible later-game players at the open slot's positions. That is optional.
- **A bye row repeats the shared week** (`index.html` `oppTxt`, the `"bye" + (oppLater(c) ? …)` branch): under the heading "Rest of season · from Wk 14", a row on bye that week still reads "bye Wk 14". The smoke check covers only rows with an opponent. This is cosmetic and rare (every pivot row has to share the week, and one of them has to be on bye in it).

**Info**
- A board whose suggestions section fails has no `matchup_state`. The page then falls back to the old guess. This is acceptable.
- The swing item "Week N vs X: as good as won" (`suggestions.py` ~1228, shown only when there is no playoff path) still repeats the hero. It was there before this branch and is outside its scope.

## Culture
- "Every starter with a game has played; a player from a later game can still fill an empty spot": 93 characters, one sentence. "Rest of season · from Wk 14": 27 characters.
- The week appears once per row or heading, as intended.

## Tests
- `python3 scripts/dev/gate.py --no-numpy`: 96 modules, 2787 tests, OK (69 skipped).
- `python3 -m unittest tests.test_page tests.test_week_timing_page`: 79 tests, OK (2 skipped). No tracked data file was rewritten.
- Deliberate breaks, then restored from git, `__pycache__` cleared, tree clean:
  - removing `and not fillable` from `week_state` fails `test_week_timing_j467`;
  - setting `trades.LATE_HOURS = 3.5` fails `test_gameclock.Survivors`.
