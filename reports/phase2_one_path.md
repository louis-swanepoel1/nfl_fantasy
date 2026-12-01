# Phase 2 of the code review: one method per quantity (30 Nov – 1 Dec 2026)

The review (`reports/code_review_2026_11_30.md`) found the same quantity computed several ways:
a player's rest of season, a lineup, an injury status and a week-keyed lookup.
Phase 2 gives each one function. This file holds what changed and what was measured.

## What changed

| Quantity | Before | Now |
|---|---|---|
| Rest of season | RB/WR/TE on our model; QB, K and DEF each on their own path; trades and other rosters on a third | `model.Ctx.ros_live(pid, sp, wk)` for every player, every roster and every view |
| Trade values | My players from the board, everyone else held flat at this week's mean | `trades.ros_weekly` reads `ros_live` for all 12 rosters and free agents |
| Next week on a fast build | Skipped, so later weeks came from a different model | The last full build's copy (`.cache/next_values_<season>_<week>.json`); a warning when there is none or it is over 30 hours old |
| A QB or K/DEF on bye | No rest-of-season value (worth 0 in trades and bids) | Scales from next week's value |
| A game already kicked off | Later weeks scaled from a value that moved during the game | The value known before kickoff (`Ctx.live_values`) |
| An absent starting QB | A backup's level for the rest of the season | A starter's level (`model.qb_out_starter`), then priced by his chance of being back |
| Week-keyed dicts | `d.get(w)` in process, `d.get(str(w))` after JSON, mixed | `scripts/weekkeys.py` |
| Bye cover | Any bench player counted, whatever his position | Only one who can legally fill the slot (`suggestions.slots_filled`) |
| Best lineup | Eight separate copies | `scripts/lineup.py` (new; callers move in the next round) |
| Injury statuses | Several lists that disagreed | `scripts/status.py` (new; callers move in the next round) |
| Section warnings | Lost: `build_board` kept a private copy of the list | One list; every section's warning reaches the top of the page |

## Measured

**Same player, same value on every board.** Before, 9 of 165 players had different weeks on two
teams' boards. Now 0 of 165, and the replacement levels are equal.

**Other teams' QBs are no longer held flat** (live build, Week 12, trade chart value):

| QB | Before | Now |
|---|---|---|
| Trevor Lawrence | 43.0 | 10.1 |
| Dak Prescott | 41.3 | 18.3 |
| C.J. Stroud | 31.7 | 13.1 |
| Joe Burrow | 56.6 | 41.4 |
| Jared Goff | 28.9 | 13.8 |

39 of 140 chart rows moved by 0.5 or more; the QBs account for almost all of the size.
Lineup, matchup odds, playoff odds (40.0%) and Future lineups on the owner's board are unchanged.

**Fast builds match full builds.** RB/WR/TE projected 5+ this week, mean gap between a fast and a
full build:

| | Before | Now, with the copy | Now, no copy (warned) |
|---|---|---|---|
| Next week | 1.33 pts | 0.0 | 1.16 |
| Rest-of-season value | 0.59 | 0.0 | 0.59 |

Running next week's model costs 34–40 s, too much for a team-news build, so the copy is reused.

**QBs on a bye** (Week 13: BAL, IND, LV, NYJ) went from no value to 11.6–14.7 a week.

**Absent starting QBs** (cached data, Week 13, card value): Purdy 1.84 → 16.93, Maye 1.69 → 15.82,
Herbert 1.25 → 11.63, Beck 0.85 → 7.68. All 48 healthy QBs and every backup who is out are identical.

**Speed.** Valuing all 12 rosters for trades: 2.57 s → 0.54 s. The offer search is 1.3 s slower
while the trade window is open (the new values pass more packages). Waiver importance is bounded:
at most 20 rows simulated in full, a longer list ranked first on 50 draws; the ten rows shown are
identical to simulating everything.

**Lineup module.** Equal to an exhaustive search on 20,000 random rosters and slot mixes, and to all
eight existing copies on this league's slots. Not yet called by the board.

## Players ruled out before they have missed a game
Return timelines only covered a player who had already missed a game. One ruled out before that
(hurt in his last game, or in practice) had no timeline, so this round counts him at half for every
later week when Out or Doubtful, and 0 on a reserve list (`waivers.absent_share`), the same for a
drop, a bid and a trade. On the live board that turns "Nothing worth claiming this week" into
"Claim Lemon for $1, drop Strange" (Strange: concussion in Week 12's game, Out).

The half was a constant, so it was checked before release against 2020–26 injury reports:

| Listed going into a week, no game missed | Cases | Back next game | By the 2nd | By the 4th |
|---|---|---|---|---|
| Out | 970 | 28% | 50% | 78% |
| Doubtful | 163 | 47% | 72% | 89% |
| Put on injured reserve | 309 | 0% | 0% | 18% |

Over the five weeks the board shows, the measured curve averages about half: Strange is worth 9.5
a week in full, 5.5 on the constant and 5.9 on the curve, and the waiver call is the same on both.
The fitted curve replaces the constant in the next pull request (`reports/returns.md`), once its
review fixes are in.

## Tests
Offline gate: 747 → 877 tests. New suites `tests.test_lineup` and `tests.test_status` are in the
deploy gate. Each new rule has a test that fails when the rule is broken (mutation checks: 24 of 24
and 17 of 17 on the rest-of-season changes).

## Left for the next round
- Switch callers to `lineup.py` and `status.py` in groups (`reports/lineup_status_inventory.md`).
- League odds, Future lineups and Coming weeks still price an absent player by their own rules.
- League odds and trade contention still hold this week's mean flat for later weeks.
- `bid_value.py`: keep each player's draws between calls (exact; about 1.7 s a build).
- The IR slot rule (IR only, or IR, PUP and NFI) needs confirming in the Sleeper app.
