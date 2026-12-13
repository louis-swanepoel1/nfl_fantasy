# Review: playoff weeks audit (`claude/playoff-audit`), 13 Dec 2026

I reviewed the branch's code against `origin/main`, not against the author's report. The branch has 7 commits: `794b2f0`, `25953c2`, `f3f4dd3`, `20c331d`, `964ff88`, `77a18d0` and the report.

**Verdict: approve, with the fixes below.** The bracket reading matches Sleeper's real data, and regular-season weeks don't change. The one timing defect would have hit the first Week 15 builds on Tuesday 15 Dec. It is fixed here.

## Checked against Sleeper's live data (fetched once, 13 Dec)
- **This league's brackets now.**
  - Winners bracket: round 1 is 3 v 5 and 2 v 9, with 8 and 7 on byes. Round 2 has `t2` null with **no** `t2_from`, because of reseeding (`playoff_seed_type` 1). There is also a 5th-place game with no links. Round 3 is the final and the 3rd-place game, both linked by `{w:m}` and `{l:m}`.
  - Losers bracket: the same shape, with round 1 10 v 11 and 1 v 6, and 4 and 12 on byes.
  - `bracket.team_week` gives the right answer for all 12 teams in Weeks 15–17: a game, a bye, or `tbd` in every later round. Nobody reads "out" or "bye" in error. `bracket.apply` pairs exactly the round-1 games.
- **Week 15 matchups.** `/matchups/15` still holds the placeholder pairs (8 v 9, 3 v 6, 11 v 7, …), as the report says.
- **Last season's finished league** (`previous_league_id`, fetched live, including its real losers bracket):
  - **The toilet bowl advances the loser.** Sleeper's `w` is the lower score in every losers-bracket game: round 1 was 11 (108.3) over 1 (142.0) and 8 (119.1) over 5 (130.7); round 2 was 7 (137.6) over 11 (151.7); and the final was 8 (91.0) over 7 (141.9), so 8 finished last.
  - So `w` is the team that goes on (toward last place). `_may_fill` sends `w` to the main path and `l` to the place game, and that is right.
  - `apply` on those brackets reproduces Sleeper's own matchups exactly in Weeks 15, 16 and 17: the same pairs, and the same null teams (4, 6, 7 and 12 in Week 15; 1, 2, 5 and 10 in Week 17).
- **Settings.** `league_average_match` 1, `playoff_week_start` 15, `playoff_round_type` 0, `last_scored_leg` 13 (last season's league: 17).

## Findings, ranked

### 1. Round 1 was read from a projected bracket (high; fixed in `fdc10ab`)
- **The problem.** Sleeper fills round 1 from the standings so far, all season long.
  - The board rolls to Week 15 once Monday night is over (`gameclock.roll_week`). That is before Sleeper scores Week 14.
  - A build in that gap read byes and opponents from the projection, with no warning, and wrote `board.bracket` states from it. A Week 14 result can still move a team into or out of a bye.
- **The fix.** `bracket.first_round_final` treats round 1 as final in either of two cases:
  - `settings.last_scored_leg ≥ playoff_week_start − 1`;
  - Sleeper's own matchups for the week already agree with round 1: each game's two teams share an id, and each bye team has none.

  Until then, `apply` pairs nobody and warns ("Week 15's playoff games aren't final in Sleeper yet (Week 14 still to be scored)"). `playoff_matchups` also drops the brackets, so no bye, game or stakes is read from a projection.
- **Why two conditions.** Requiring both keeps a late `last_scored_leg` from hiding a week that Sleeper has already set.
- **Live result.** On today's data the board reads not final, which is correct. Later rounds were already safe: their slots stay empty, and `w` stays null until Sleeper processes the round, so they read `tbd`.

### 2. Lineup advice in a week with no game (medium; fixed in `bc42151`)
- **The problem.** On a bracket bye, or once the team's season was over, This week still suggested "Start X at FLEX; bench Y", auto-subs and late swaps.
- **The fix.** These are replaced by one line: "No game this week: Bye in the toilet bowl; your lineup doesn't count this week".

### 3. The live Wrap's median line in playoff weeks (medium; fixed in `f437790`)
- **The problem.** `wrap_live.from_board` built `median` ("Median: 5th of 12, … clear of the cut") every week. The branch turned the median off only in `sim.matchup_block`.
- **The fix.** It now reads `sim.median_week`, the same rule.

### 4. The wording of place games (low; fixed in `d586118`)
- **The problem.** `stakes.no_stakes` said "3th place". It also said "5th place in the toilet bowl" for a game that decides 7th and 8th, because toilet-bowl places count from the bottom (`draft_board.final_places`).
- **The fix.** It now says "the 3rd-place game" or "a place game in the toilet bowl".

### 5. Two integration points were untested (low; test added in `4d46fbf`)
- **The gap.** The suite still passed with `model.build_board`'s `board.bracket` block removed, and with the `playoff_matchups` call removed from `gather`.
- **The new test.** It builds the owner's board and a rival's board (`league_boards.team_inputs`) from fixture inputs with a bracket, and checks each team's own opponent. The `gather` call remains covered only through `playoff_matchups` itself.

### 6. Not fixed (for the next jobs)
- **Weeks with no game still count in waivers.**
  - `stakes.future_value` and `gain_ros` still count weeks the team doesn't play: a Week 17 gain for a team whose season ends with a Week 16 place game. A this-week-only move can therefore survive `prune_plan` on later-week value that can't happen.
  - The waiver valuation itself (bids, ranking, `DropCost`) doesn't know the bracket either. This belongs with the report's item 1 (the bracket-aware `league_block`), not a patch in `prune_plan`.
- **The Wrap under way uses Sleeper's matchups.** During a playoff week, `wrap.build` takes the opponent from Sleeper's own `/matchups/{week}`, not the rewritten matchups. Last season, Sleeper's matchups were bracket-correct by the time each week's games began, so the risk is low. Check it on Thursday 17 Dec.
- **`path_state` uses 99.5%, not 100%.** "You're in the playoffs whatever happens" is stated at 99.5%+ on every reachable total. That is fine in practice, but it is a simulated certainty.
- **Hard-coded weeks.** `season_weeks(last=17)` and the existing week constants hard-code Weeks 15–17 (report item 8).
- **Page items 1–7 in the report still stand.** The new `no_game` suggestion kind needs no page change, because it renders as an ordinary suggestion.

## Questions from the brief
- **Do regular weeks change?** No.
  - `playoff_matchups` returns before any fetch when `round_of` is None (weeks before `playoff_week_start`).
  - `board.bracket` is built only from brackets fetched in a playoff week.
  - `matchups_by_week` covers only the regular weeks.
  - `BR.opponent` gives what the old code gave whenever ids aren't null.
  - `median_week` is True for every regular week when `league_average_match` is on. It now also turns the median off in a league without one, which is correct.
- **Every member's board.** `team_inputs` carries the brackets and the rewritten matchups, and each board's `bracket` is computed for its own `roster_id`. My new test covers both.
- **Is `median_week` read from settings?** Yes: `league_average_match` and `playoff_week_start` come from settings, and it is off only from `playoff_week_start` on.
- **Double counting or a dropped game?** Neither. `apply` gives the same id to exactly the two teams of a set game. It gives null to byes, teams that are out, and games not yet set, and warns on the last. Matchup ids are `1000 + 100·bracket + m`, so they are unique across the two brackets.
- **Are the tests real?** I reverted each fix in a scratch edit. The `median_week` gate, the `tbd` path, `no_stakes` and each of my fixes all fail their tests when reverted.
  - The report says `test_bracket` has 29 tests; it had 26.
  - A pitfall: a same-length scratch edit reverted within the same second can leave a stale `.pyc` behind. Run mutation checks with `python -B`.

## Tests run (numpy hidden, `python -B`)
- `tests.test_bracket`: 32 tests, all passing (26 before this review, plus 6 new).
- The affected suites, in one process: `test_bracket`, `test_sim`, `test_odds_cover`, `test_stakes`, `test_suggestions`, `test_future`, `test_league_sim`, `test_wrap`, `test_ledger`, `test_wrap_live`, `test_league_boards`, `test_sched_view`, `test_cards_absence`, `test_draft_board`, `test_switch_board` and `test_week_timing_j467`. That is 475 tests, all passing (1 skipped).
- The full `OFFLINE_TESTS` list from `board.yml` (94 modules): 2,744 tests, all passing (78 skipped).
