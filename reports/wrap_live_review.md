# Review: the Wrap during the week under way (8 Dec 2026)

Scope: `scripts/wrap_live.py`, `build_board.wrap_week`, `tests/test_wrap_live.py`, the page (`wrapLive` in `index.html`), smoke and page tests. Run on the real Week 13 board (`wrap.live`) and the fixture, at 360 and 390 wide, both themes.

## Verdict: approve with fixes

Numbers agree with the board data (points, expected, net, win chance before/now, N of M, arrows). Pre-kickoff numbers come from the ledger (`pre.source` is "ledger" on every row of the real board). A player still to play shows only a name. The page passes smoke on the real board (no sideways scroll, no target under 44px, no JS error, both themes). Two design points matter before this ships: the Suggestions strip on the Wrap view still talks about last week, and the live story disappears at the roll.

## Findings

Fixed (own commits, with tests):
1. **Medium: `index.html` `wrapLive` headline.** Trailing with `win_prob_now` null read "As good as lost" (`null <= 0.01` is true in JS). Now guarded with `isNum`. Test `test_wrap_live_trailing_without_odds` fails without the fix.
2. **Low: test gap.** Flipping the page's `WV_ARROW` (up shown as down) passed every page test. `LIVE_EXPECT` now expects "▲ TDs" and "▼ Snaps"; the flip fails.

Design points (not changed):
3. **Medium, timing, `build_board.wrap_week` (:42-54).** The live block ends 4 hours after the last game (Tuesday ~13:00 SAST after Monday night), when the board rolls to the next week. From then until Thursday's first kickoff the Wrap is the old-shape retrospective of the week, built from nflverse stats that lag about a day, so it can be thin or stale on Tuesday afternoon, and the verdict view ("what hit", "Your calls") the reader saw on Monday night is gone. Better: freeze the last live block (cache or ledger) and keep it as the Wrap's lead until the next week's first kickoff, with the old review as the fold once it is ready. This matches the brief ("when the first game of the new week kicks off, the page is about that week").
4. **Medium, `suggestions._finished_wrap`.** During a live week the Wrap view's Suggestions still say "Week 12: 18.4 points left on your bench", "Lesson: Smith missed by 42.3", "Scorecard: WR projections run off". That contradicts "the whole page only about that week". Suggestions for the Wrap view should come from the live block, or be hidden while it shows.
5. **Low-medium, `wrap_live.state` (:~262).** "final" is the clock (kickoff + 3h30). An overtime or delayed game is marked final with partial points: a verdict, "won"/"lost" (`mstate`, all-final by clock) and the hit counts can be wrong for a while. Prefer Sleeper's game status or the player's stat line settling.
6. **Low, `wrap_live.build` verdict for a starter who didn't play.** He gets a range verdict and counts in `range_hits` ("In our range") while the pill says "Didn't play". Count only starters who played, as `metrics` does.
7. **Low, `index.html` What hit "Off:" list.** Cut to 4 names with no "and N more" (Yards 0 of 5 lists four).
8. **Low, DEF points allowed.** The ▼ is "fewer than expected", which is good news; the chip colour carries it, but "▲ above, ▼ below" in the header does not say so.

## Other checks
- **Both shapes.** Old shape renders as before (`test_wrap_old_shape`); live with no `prev` has no fold; sparse and bare blocks render without NaN/undefined. How this works still gets the accuracy table: `finishedWrap` reads `prev`.
- **Other teams / `?team=`.** `win_prob_before` is null for them; the page hides that sentence. A starter with no ledger entry reads "No number from us". Not run against a real other-team board (none on hand).
- **Mutations I ran.** (a) Page shows a projection for an unplayed player: `test_wrap_live_breaks` fails as intended. (b) Flip the gap direction in `wrap_live.checks`: 2 `test_wrap_live` failures. (c) Flip the page arrows: passed before fix 2, fails now. Tree restored from git.

## Culture list (real Week 13 board)
Numbers shown twice:
- The score 102.1 is in the lede and again as the sum of the window duels; the "we expected" per window repeats in the worm's dashed line.
- Each beat gives the stat three times: the chip ("▲ TDs"), the driver sentence ("2 TDs against the 0.3 we expected") and the same stat again under "What hit" with the same names and arrows in "Off:".
- "Your calls" (+3.1, +6.2) repeats the net already in the lineup/duel numbers.
- Daniels (hurt, 9 snaps) is counted five times in What hit (Snaps, Passes, Pass yards, Pass TDs, Rush yards, all "0 of 1").

Lines that do not change what the reader understands:
- What hit rows with n = 1 (Kicks tried, Field goals, Extra points, Sacks, INTs, Fumbles: 1 of 1). Seventeen rows is the opposite of "few stats that changed the result". Show only stats with n of 3+ or with a miss that drove a result, and fold the rest.
- "Scores as of Tue 01:38" next to the header's "Updated" time.
- The duplicate "Game by game" visible heading plus screen-reader heading is fine; the per-window "As expected: ..." line is the weakest of the quiet lines.

## Gate
Gate (`scripts/dev/gate.py --no-numpy`): 2598 tests OK (67 skipped), 716 s. `tests.test_wrap_live`: 27 OK; the wrap page tests OK.
