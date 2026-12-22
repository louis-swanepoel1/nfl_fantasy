# Matchup wording audit (21 Dec 2026)

Owner, 21 Dec 2026: ""This week" page says "as good as won" for me. Not entirely truthful. It is won. All my players and my opponent's players have played. The comments/descriptions must be 100% accurate. Check them."

## The settled rule
`suggestions.settled` (page twin `settledAt`): every Sleeper starter on both sides (`matchup.my_starters`, Sleeper's lineup as set, and `matchup.opponent_starters`) has a game final by the one week clock (kickoff + `GAME_LENGTH`), or no game this week. A starter with no game, or an empty spot (`my_empty`, `opponent_empty`), counts as done only once no game of the week is still to kick off, since a manager can still put a later player there. Then `matchup_state` is "settled" (between "decided" and "over"), `matchup.result` is won / lost / tied from Sleeper's points (`my_points`, `their_points`, added in `sim.matchup_block`), and `matchup.outcome_line` is set. A board without `my_starters` (older builds) is never settled. A page built before the last starter's final moves to settled on its own clock but shows "All played; the score is in Sleeper" (the build's points are stale), never a result.

Note: Sleeper's points can still move with Thursday stat corrections; the result is Sleeper's, as Sleeper shows it.

## Every outcome or certainty sentence

| View | String | Shown when | Could it be untrue? | Fix |
|---|---|---|---|---|
| This week hero | "As good as won" / "As good as lost" | decided (98%+ odds, games under way) | Yes: said when every starter had played (settled) | settled → "Won/Lost/Tied" with the score and the outcome line; "as good as" only decided-but-not-settled |
| This week hero | "Live" | a game has kicked off | Yes when settled | settled has its own card ("Every starter on both sides has played") |
| This week hero | "Won" / "Lost" (over) | week over and odds 98%+ | Yes: odds, not the score | result from Sleeper's points (`matchup.result`); without them "Week over" |
| This week suggestion | "Won Week N vs X" | over, odds extreme | Yes: same | from points, else "Week N vs X is over"; settled: no suggestion (hero says it) |
| Waivers plan | "No moves needed this week: you've as good as won" | plan.decided "won" (3-point swing can't move it) | Yes when settled | settled/over: "you've won" / "it ended level" / "No moves can change this week" |
| Waivers suggestion | "No moves needed this week" + "100% to win and ...% to top the median" | plan decided | A chance worded for a fact | settled: "Week N is won; no pickup adds enough for later weeks" |
| League suggestion | "Week N vs X: as good as won/lost" | this week's odds 98%+ | Yes when settled | settled: "Week N vs X: won/lost"; a tie: no line ("if win/lose" don't apply) |
| League suggestion | "Week N vs X is a must-win" | playoff swing 30+ points | Yes: a loss often left 9%+ | must-win only when playoffs with a loss are 0; else "is a big swing" |
| League suggestion | "Playoffs clinched" / "Out of the playoffs" | every reachable total 99.5%+ / 0.5%- | Yes: 99.5% isn't clinched | "clinched"/"Out" only when every total is exactly 1/0 in the draws; else "all but" |
| League path line | "You're in the playoffs whatever happens ..." / "Out of the playoff race: the toilet bowl decides last place" | same | Yes, same | same exactness rule, else "all but in" / "All but out ... likely decides" |
| League bracket line | "Win and you can't finish last" / "lose and you finish last" / "title is still out of reach" / "title chance is gone" | odds under 0.5% / over 99.5% | Yes for near-certainties | certain words only at exact 0 or 1 |
| League odds words | "none" / "certain" | under 0.5% / over 99.5% | Yes | exact 0/1 only; else "under 1 in 100" / "over 99 in 100" |
| League "Each week on its own" | the row dropped / "Under way" | over / live, decided | "Under way" when settled | settled counts as over (row dropped, no "win and ..." line) |
| Wrap live | "You won this one." / "Week N: won" / " · final" | every starter's game final | Yes: a starter on bye or an empty spot could still take a Monday player | the same open-spot rule in `wrap_live` (won only when no game is to kick off); " · final" only with a result |
| Wrap live | "As good as won." / "Ahead, and still live." | leading, 99%+ | No (hedged; starters left) | none |
| Wrap live | "Final scores aren't in yet ..." / "Week N is over" | frozen before finals | No | none |
| Wrap finished | result hero from `wrap.review` | after the week | No (Sleeper's final) | none |
| Future lineups | "Week N is over" (`coming.py`) | `GC.week_over` | No | none |
| No-game card | "Bye this week" / "Your season is over" / "Opponent not set yet" | `bracket.now.state` | No (Sleeper's bracket) | none |
| Bracket label | "Toilet bowl, round N" / "Title game" / "Nth-place game" | bracket game | No | none |
| Player rows | "clinched playoffs" / "eliminated, playing for pride" (NFL team) | team-state data | No (data) | none |

Known limits: odds of exactly 0 or 1 come from the draws (20,000 runs), so an outcome possible at under 1 in 20,000 can read as certain; bracket structure makes the toilet-bowl and title cases exact.

## Outcome line
`suggestions.outcome_line`, on every member's board (`board.matchup.outcome_line`), shown on the hero only when the build saw the matchup settled or over. Templates per outcome (`OUTCOME_LINES`), a stable SHA-1 of roster id, season, week and outcome picks one; never names a member; ≤ 140 characters, ≤ 2 sentences.
- Regular season: won / lost / tied; the median only once the whole week is final and the live Wrap's median block holds the finals.
- Title round: won → still alive (champion in the final); lost → out of the title race (runner-up in the final).
- Winners' place game N: "3rd place is yours." / "You finish 4th." (the hero already says Won/Lost and names the game).
- Toilet bowl (loser advances): won → can't finish last; lost → still in the last-place race; the final: lost → last place, won → not last.
- Toilet-bowl place game (p 3 or 5): last place is out of reach whatever the score (only the p=1 game decides last), so "Last place was never in play here; ...". Tie in a bracket: "the bracket's tiebreak decides". An unknown game, or a playoff week whose board has no bracket: no line (the result alone would repeat the hero; regular-season words would be false).
- Bye / no game: no matchup card, no line (the no-game card).

Review (21 Dec 2026): the generic "Won." / "A loss." fallback repeated the hero's head and was dropped; toilet-bowl place games (the owner's own Week 16 case: win 7th, lose 8th) now say last place was never in play; regular-season lines are withheld in a playoff week without a bracket.
