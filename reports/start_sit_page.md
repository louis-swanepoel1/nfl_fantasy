# Start/Sit tab (page, 14 Dec 2026)

Owner: "I want the trade tab to sit under 'more'. What I want as a main tab is a start-sit tab where any two players can be selected and one is lit green." / "No preselected players... Absolutely any player can be selected... Should work in the same timing as 'this week' tab." Mockup: `reports/mockups/start_sit_owner_2026_12_14.jpg`. Data: `board.start_sit` (`reports/start_sit_build.md`).

## Page
- Bottom bar: This week, Waivers, Start/Sit, Wrap, More. Trades is a row in More (shown only when `board.trades` exists); `#trades` and `#/trades` still open it and light More. Start/Sit is `#/startsit`.
- View: two halves with a thin divider, each a silhouette placeholder (inline SVG on theme tokens), "Player 1/2" and a "+ Tap to Choose" pill (44px+). Empty on every load; nothing is stored.
- Chooser: full-screen sheet over all rows. Type-ahead on name (accents, case, `.`/`'`/`-` ignored), a token also matches a team code or position; chips All/QB/RB/WR/TE/K/DEF; at most 50 shown (name-prefix first, then rows with a number, then higher number); the other half's player is left out. Escape or the close button shuts it.
- A filled half: name, position, team and opponent, kickoff in the viewer's own time (`localWhen`), the big number `v`, the floor–ceiling bar (`spanMini`, both bars on one scale), chance to play and listing when in doubt, points so far and Final/Game on once kicked off, a Change button.

## Verdict (`ssVerdict`)
- Both have numbers: higher `v` is green with a "Start" label (border, fill and text, not colour alone), the other "Sit". Equal at one decimal: "Too close to call", neither green.
- Ruled out loses: the other (with a number) is green and the line says "X is ruled out". Otherwise a bye, no projection or two ruled-out players: no green, a plain line for each.
- Won't be started (review, 14 Dec): a row with a number and `x` (the lineup's `model._available` says no: Doubtful, in an IR spot) loses to a row without it, whatever the numbers ("X is Doubtful"); two such rows compare on number. As Your lineup, which never starts a Doubtful player.
- What a row is reads its fields first (`ssKind`): no number and no team → "isn't on a team"; no number and no game in `g` → bye; `x` with `pp` 0 → ruled out; `why` only to tell ruled out from no projection when `v` is null.
- No shared slot (`ps[a.p]` and `ps[b.p]` don't meet): green still goes by number, plus "They can't fill the same lineup spot in this league" (no "slot" in page text, owner 3 Dec).
- Both kicked off: compared on `v` (the pre-kickoff number), points beside each, "Both games have started".
- Timing: the section's week must equal the header's, else "Start/Sit isn't available on this board yet" (also when the section is missing). A game's state reads the page's clock (`gameState`), as This week does.

## Tests
`tests/test_page.py` (`test_start_sit_*`) driving `tests/smoke.mjs` `startSitFlow`; deliberate breaks (preselect, lower lit, equal lit, ruled-out wins, slot line gone, the word "slot", Doubtful lit, no team read as bye, Trades gone from More, Trades back in the bar, colour-only green) must fail.
