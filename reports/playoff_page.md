# Playoff weeks on the page (Weeks 15–17), 13 Dec 2026

Page job for `reports/playoff_audit.md` ("Page changes for a later page job") and `reports/bracket_odds.md` ("Page changes needed"). Only `index.html`, `tests/smoke.mjs` and `tests/test_page.py` changed. Everything reads the build's fields; the page draws nothing from Sleeper's numbers.

Fields read: `board.bracket.now` / `.weeks` (state `game`, `bye`, `tbd`, `out`; bracket, round, stakes, place), `league_odds.bracket` with per-team `bracket`, `title_prob`, `last_prob` and `playoff_swing`, `future.no_game`, `coming.no_game`, `waivers.plan.decided == "no_stakes"` with `decided_why`, drop rows' `title_cost` / `last_cost`, `teams.json` `record`.

## What each state looks like

| State | This week | League (More) |
|---|---|---|
| **Winners-bracket game** | Hero as before, plus one line under the score: **Playoffs, round 1** · win to stay in the title race. Round 3 reads **Title game** · win it and you're champion. | "Title odds" card: one tile (chance to win the title), a line "Win and the title is about 1 in 4; lose and your title chance is gone." |
| **Toilet-bowl game** | **Toilet bowl, round 1** · the loser moves toward last place. The final reads **Toilet bowl final** · the loser finishes last. | "Last place" card: one tile, and "Win and you can't finish last; lose and last place is about 1 in 6." |
| **Place game** (3rd, 5th, or in the toilet bowl) | **5th-place game** · it decides none of your goals. Waivers say "No moves needed this week" with that reason. | "Your season's goals are settled" note. |
| **Bye** | The lineup, auto-subs and late swap are gone. One card: **Bye this week** and "Next game: Week 16, toilet bowl, round 2." (or "its opponent is set once this week's games are scored"). Suggestions keep the build's single "No game this week" line. | The week line says "No game for you in Week N." |
| **Opponent not set** (`tbd`) | A card above the lineup: **Opponent not set yet**, "Week 16's game isn't set in Sleeper yet: it follows Week 15's results." The lineup stays. | as the bracket says |
| **Season over** (`out`) | **Your season is over**: no game this week or after, moves are for next season's keepers. No lineup. | "Your season's goals are settled." Menu line "Season settled". |

- **League view** is no longer hidden when `league_odds.bracket` is true. The Playoffs, Bye and Wins columns, the tiles for them, "Your path to the playoffs" and the backtest sentence are gone. A folded list shows the two brackets as they stand: playoff teams by title odds, toilet-bowl teams by last-place odds, and any team out of both. "Each week on its own" is folded and reads `playoff_swing`.
- **Menu line** reads "title 14%", "last place 14%" or "Season settled".
- **Team picker** already preferred `teams.json` `record`; league odds is only the fallback. New test: no league odds anywhere, records still show.
- **Future lineups**: a `no_game` week is a tab with its reason and no lineup. **Coming weeks** lists those weeks under Week by week with their reason, shows "–" in the Playoff opponents table, and still draws when every week left is a no-game week.
- **Waivers**: the plan line reads `no_stakes`: "No moves needed this week" and the reason. The keeper-stash drop line reads `title_cost` / `last_cost` in the playoffs ("title odds −0.4%", "last-place odds +0.3%", or "no change to your title or last-place odds").
- **Wrap**: a playoff week with no result, no opponent and no opponent points reads **Bye week** ("no result to review"). While a bye week is under way, the Wrap shows the same card with last week's wrap one fold away.
- **Trades** (Get a pick team rows): "N% playoffs" becomes "N% title" when the team has title odds, or nothing.

## Tests

`tests/test_page.py` has a synthetic playoff board per state (`playoff_board`: winners, toilet, bye, after_bye, place, title, tbd, out), in the shapes the build writes. `tests/smoke.mjs` gets playoff rules, each held by a test that breaks the page on purpose and expects a failure (`test_playoff_rules_are_load_bearing`):

- League hidden in the playoffs.
- No bye card; lineup advice on a bye.
- No bracket label.
- Playoffs/Bye columns or the path back in the League view.
- A wrong menu line.
- Future lineups and Coming weeks dropping their no-game weeks.
- No `no_stakes` line on Waivers.

Existing rules (no JS error, 44px targets, no sideways scroll, no Sleeper numbers outside How this works, the first-screen rule) run on every playoff board. The generic checks were adjusted in two places so that they hold for the new states: the Wrap's "player review" heading is not required for a bye week, and "What you need" is not required when no week is left to cover.

## Missing or odd build fields (not changed, scripts/ untouched)

1. `future.build` returns `None` when every week left is a no-game week, so `future.no_game` is lost for a team whose season ends after this week. Coming weeks still has `no_game`; the page copes with either.
2. `board.bracket.now` carries no reason for `tbd` or `out`. The page words them itself, matching `bracket.no_game_reason`.
3. `league_odds.teams[].bracket` says which bracket a team is in, but nothing carries the other teams' pairings, so the page lists the brackets by odds, not as a tree.
4. A bye week's Wrap has no explicit flag. The page infers it (playoff week, no result, no opponent, no opponent points).
5. `suggestions.bracket_odds_item` repeats the title or last-place odds and the win/lose split that the League card now shows. Each suggestion is one tap and the card carries one line, but a reader sees the same fact twice. Drop one side in a later pass.
6. Trade `pick_hunt` rows carry `playoff_prob` only; `title_prob` would let the page show it for every team.
