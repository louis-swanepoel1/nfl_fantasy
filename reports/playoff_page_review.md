# Review: playoff weeks on the page (`claude/playoff-page`), 13 Dec 2026

An independent review of the 5 page commits on `origin/claude/playoff-bundle` (`b490df7`..`62bbf6c`), read against the bundle's code (the `index.html`, `tests/smoke.mjs` and `tests/test_page.py` diff, plus `scripts/suggestions.py`, `scripts/bracket.py`, `scripts/wrap.py` and `scripts/coming.py` for the fields), not against the author's report.

**Verdict: approve with fixes.** Two fixes are committed here: `c0e3a6f` and `d0510d6`.

## Findings, most important first

1. **The same fact twice on one screen (fixed, `c0e3a6f`).** The author flagged this in note 5. It turned out to be wider than the League card.
   - **League.** `suggestions.bracket_odds_item` ("Last place 14%", "Week 15: last place 0% with a win, 17% with a loss") sat right above the card's tile (14%) and its week line. The "Each week on its own" fold also gave this week's win and lose odds a third time. On a settled team, "Your season's goals are settled" appeared in both the suggestion and the card.
   - **This week, on a bye or once the season is over.** The build's "No game this week … your lineup doesn't count this week" suggestion repeated the card. Once the season is over, the Coming weeks line ("No games left this season") also repeated the card's "none after it".
   - **Fix, page side.** `renderSuggestions` leaves out a suggestion whose kind the view's own card already says (`SAID`: League with `#bracket-odds` drops `bracket` and `odds`; This week with `#no-game` drops `no_game`). The fold drops this week when the card shows the week line. A season-over week draws no Coming weeks line. The smoke test mirrors the filter (`SAID_BY_CARD`).
   - **New smoke checks.** A suggestion repeating the card's tile; "goals are settled" or "neither the title nor last place" said twice; this week's "N% with a win, M% with a loss" under the week line; and on This week, "lineup doesn't count", "season is over" or "no game(s) left/for you" said twice.
   - **Tests.** The playoff fixture now carries the build's own League suggestion (`suggestions.league_odds`). Four deliberate breaks in `test_playoff_rules_are_load_bearing` each fail the smoke test.
   - **Effect.** League in the playoffs shows no suggestion of its own: its only one was the card's content. Nothing else lost a line.
2. **The loosened smoke checks reached further than the playoff states (fixed, `d0510d6`).**
   - **"What you need".** It was skipped for any board with an empty `coming.weeks`, a regular-season board included. Now it is skipped only when every week left is a no-game week (`coming.no_game` set).
   - **Wrap "player review".** It was skipped for any week 15+ wrap with no result and no opponent. The skip now uses the page's own `wrapBye` test (opponent points null too, and a bracket on the board). A skipped wrap must now say "Bye week" (deliberate break added).
   - Neither check could fire on the normal regular-season fixtures, so nothing broke. They were looser than intended.
3. **Inferred states are safe (no change).**
   - `noGameWeek`, the `tbd` card, `bracketLine`, the Wrap's no-game branch and `IN_BRACKET` all need `board.bracket.now` or `league_odds.bracket`, which exist only in playoff weeks.
   - `wrapBye` needs week ≥ `playoff_week_start`, no result, no opponent, `opponent_points == null` and a bracket. `scripts/wrap.py` sets `opponent_points` from `BR.opponent(...)` (with no opponent only on a bye) and fills it with 0, not null, when the opponent has no points yet. So a live or unscored game is never read as a bye.
   - The Wrap's live branch needs `noGameWeek(b)` and `live.week === b.week`.
4. **Wording reads well.**
   - "Toilet bowl, round 1 · the loser moves toward last place", "Toilet bowl final · the loser finishes last", "Title game · win it and you're champion", "Bye this week" with "Next game: Week 16, toilet bowl, round 2." are all correct for a loser-advances bracket.
   - The League line in words ("Win and you can't finish last; lose and last place is about 1 in 6") avoids a second percentage next to the tile.
5. **The regular-season page is unchanged.**
   - Every new branch is gated as in point 3.
   - `pickHunt`'s meta now joins its parts, but gives the same string outside the playoffs.
   - `decidedLine` gains `id="decided"` (no visual change).
   - `futureCard` concatenates an empty `no_game` list and sorts already-sorted weeks.
   - The full `tests.test_page` run (below) covers the normal fixtures.

## Minor, not changed

- Trades' Get a pick rows show no odds in the playoffs, because the build's `pick_hunt` rows carry no `title_prob` (author's note 6). That's acceptable after the deadline.
- The bye card says "your lineup doesn't count in Week N". That's accurate. "Your points don't count" might read more naturally, but it's a matter of taste.
- The author's notes 1–4 and 6 (missing build fields) stand as written. They are build jobs.

## Tests run

- `python3 -m unittest -k test_playoff tests.test_page`: 5 tests OK (all playoff boards, the load-bearing breaks including the five new ones, Future/Coming no-game weeks, Waivers no-stakes, picker records).
- `python3 -m unittest tests.test_page` (full, after both fixes): 83 tests OK, 2 skipped (no live board built), 905 s.
- `PYTHONPATH=<dir with a numpy.py raising ImportError> python3 -m unittest tests.test_public_board`: 17 tests OK.
