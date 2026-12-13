# Playoff weeks audit (Weeks 15–17), 13 Dec 2026

This audit covers how the board behaves in the fantasy playoff weeks for four kinds of team: one in the championship bracket, one in the toilet bowl, one on a bye, and one that has been eliminated. The owner (roster 11) is in the toilet bowl as the brackets stand during Week 14, playing 10 in round 1.

**Evidence.**
- **This league, fetched once during Week 14.** I fetched `/league`, `/winners_bracket`, `/losers_bracket`, `/matchups/15` and `/rosters`. The settings are `playoff_week_start` 15, `playoff_teams` 6, `playoff_seed_type` 1, `playoff_round_type` 0, `league_average_match` 1 and `max_subs` 2.
- **Last season's league, from the cache** (`.cache/sleeper_league_1180793812712361984_matchups_15..17.json` and `sim_winners_bracket_2025.json`). In Week 15, Sleeper gave a null `matchup_id` to the four bye teams (4 and 12 in the winners bracket, 6 and 7 in the toilet bowl). In Week 17, the four teams from the two 5th-place games (1, 5, 2 and 10) were null. All 12 teams played in Week 16, because both 5th-place games are played that week.
- **Test shapes.** `tests/test_bracket.py` holds both bracket shapes as fixtures. Last season's losers bracket is rebuilt from those matchups, with the lower score going on.

## Defects, ranked

### 1. League odds, move stakes and bid weights all switch off from Week 15 (high; not built)
- **What's wrong.** `league_sim.league_block` returns `None` once `week >= playoff_week_start`, so every playoff-week board has no `league_odds`. That causes the following:
  - **League view hidden.** `index.html` `renderLeague` hides the League view and its menu item, so there are no title or last-place odds during the playoffs.
  - **Picker records missing.** The team picker's records come from `league_odds` (`recordsOf`), so they disappear.
  - **No move decisions.** `stakes.weigh_plan` returns early, so moves get no claim now / wait / skip decision. `avoid_last` never prices a toilet-bowl pickup, and the title weight never prices a pickup for a team still in the championship bracket.
  - **Bids on a guess.** `waivers.my_playoff_prob` returns `None`, so the bids and `DropCost` weight Weeks 15–17 at "assumed 50% playoff chance" (0.75× each) for every team. An eliminated team still bids for weeks that carry no goal, and a team in the title race underweights its own weeks.
  - **Keeper stashes unpriced.** `waivers.price_stashes` prices drops against an empty `week_values`, so a keeper stash costs nothing this season.
  - **No playoff matchups ahead.** Future lineups have no playoff matchup for the weeks still to come.
- **Who sees it.** Every board, in every bracket state, every playoff week. The toilet-bowl owner's advice never uses `avoid_last`.
- **General fix (larger).** From Week 15, `league_block` should build a bracket block instead of returning `None`:
  - **Seeds and results.** Take the seeds and results from the brackets (`bracket.py`: games set, `w`/`l` played, from-links). Draw only the games still to play: this week from `live_dist` and the sim's distributions, later rounds re-seeded as Sleeper does.
  - **Output.** Each team's `title_prob` and `last_prob`, standings as they are (`wins_now`/`losses_now`, so the picker keeps its records), and a `playoff_swing` per remaining week. That swing takes `p_play` from `bracket.team_week` (1 for a game that's set, 0 for a bye or out) and the counterfactual title or last-place gap from flipping my result. Set `path` to `None`.
  - **What it fixes downstream.** `stakes.week_values` then works unchanged. `my_playoff_prob` should give way to per-week goal weights for bids and `DropCost`: `title` × the title gap on the main path of the winners bracket, `avoid_last` × the last-place gap on the main path of the toilet bowl, and 0 for a place game, a bye or a season that's over. An eliminated team's bids are then its keeper dollars only, and FAAB is still worth nothing after Week 17 (`bid_value.dollars_per_week` already treats it so).
  - **Test.** Synthetic brackets in each state, with the odds summing to 1 per place. Then the toilet team's stake flips sign with `avoid_last` 0, and the title team's stake grows with its title gap.

### 2. A playoff week's opponent came from placeholder matchup ids (high; fixed in `794b2f0`)
- **What's wrong.**
  - **Placeholder pairs.** Until the bracket is processed, Sleeper's `/matchups/{week}` holds the regular schedule's pairs for a playoff week. During Week 14, Week 15 showed 11 v 7; the toilet bowl has 11 v 10. The board takes the opponent, the odds, the median and the live Wrap from `matchup_id`.
  - **Two missing reads.** The board never read the brackets for the matchup, so it had no notion of a bye, a game not yet set, or a team that's out.
- **Who sees it.** Every team, from the build that rolls to Week 15 (after Monday night) until Sleeper rewrites the week's matchups, and again for Weeks 16 and 17. It also hits any team that Sleeper leaves on a placeholder.
- **Fix.** New `scripts/bracket.py` sets out each team's week: a game (with its opponent), a bye, a game not set yet (`tbd`) or out, and what it's for (title, last place, or a place game).
  - **Matchup ids.** `build_board.playoff_matchups` fetches both brackets on playoff-week builds and rewrites `matchup_id` from them. A team with no game, or whose game isn't set yet, gets null, so it has no opponent rather than a fake one, and a warning says the game isn't set.
  - **Board field.** `board.bracket` (`weeks`, `now`) carries the team's weeks. Every team's board gets it, because `league_boards.team_inputs` copies the inputs.
- **Tests.** The real 2026 shape and last season's finished shape: byes, 5th-place teams out in Week 17, the decided-round rule, and placeholder pairs replaced.

### 3. A median game in the playoff weeks (medium-high; fixed in `25953c2`)
- **What's wrong.** `sim.matchup_block` computed `beat_median_prob` every week, whatever the league setting or week. In Weeks 15–17 it showed in three places:
  - the hero ("… to top the median");
  - the waiver suggestion;
  - `stakes.week_help`, which `prune_plan` uses to decide whether a this-week move is needed.

  Sleeper's `league_average_match` is a regular-season game; the playoffs are bracket games only. Records can't confirm this, because playoff results never enter them. This is Sleeper's documented behaviour.
- **Who sees it.** Every team with a game in Weeks 15–17. Before the fix, a league without a median game also had the line in the regular season.
- **Fix.** `sim.median_week(settings, week)`: no median when `league_average_match` is off or the week is a playoff week.

### 4. The Wrap and the ledger grader paired two bye teams (medium; fixed in `f3f4dd3`)
- **What's wrong.** `wrap.py` and `grade_ledger.py` matched opponents with `m["matchup_id"] == mine["matchup_id"]`. A bye has a null id, so `None == None` made another bye team the opponent, and the Wrap called the week won or lost. `wrap_live` already guarded against this.
- **Who sees it.** Byes in Week 15 (seeds 1 and 2, and the two worst records), and teams with no game in Week 17.
- **Fix.** Both now use `bracket.opponent`, which treats a null id as no opponent. A source check in the tests keeps the old pattern out.

### 5. Future lineups and Coming weeks showed weeks the team doesn't play (medium; fixed in `20c331d`)
- **What's wrong.** Both views ran every week to Week 17, which caused two errors:
  - A team out of both brackets after Week 16 (the two 5th-place games) got a Week 17 lineup and need row, and a Week 15 bye got a lineup to set.
  - The Weeks 15–17 opponent rows listed weeks with no game.
- **Fix.** `bracket.plays` reads `board.bracket.weeks`. A bye or "out" week is listed under `no_game` with its reason ("Bye in the toilet bowl", "No game: your season is over"). A week whose game isn't set yet (`tbd`) stays. Coming weeks' summary now ends at the last week the team plays.

### 6. The waiver plan in a week with no game or a place game (medium; fixed in `964ff88`)
- **What's wrong.** A bye week has no matchup, so `prune_plan` dropped every this-week move as "0% to win either way". A 3rd- or 5th-place game, which decides none of the owner's goals, kept K/DEF streams as if the week counted.
- **Fix.** `stakes.no_stakes` reads `board.bracket.now`:
  - **Plan.** With no game, or a place game, a move that only helps this week leaves the plan with that reason, and its K/DEF stream becomes a hold. Moves with later value stay.
  - **Flags.** `plan.decided` is `"no_stakes"`, with `plan.decided_why`.
  - **Suggestion.** It says "No moves needed this week" and gives the reason.

### 7. The playoff path line once the race is settled (low-medium; fixed in `77a18d0`)
- **What's wrong.** In the last regular week, a clinched team read "0 of the 2 win points left gets you in about 100% of the time". An eliminated team read "Playoffs are a long shot: 0%", or "even all of them make the playoffs only 0% likely". Neither points the toilet-bowl team at last place.
- **Fix.** `league_sim.path_state` returns "in" or "out" when every reachable total is 99.5%+ or 0.5%-. Then:
  - the path line says "You're in the playoffs whatever happens…" or "Out of the playoff race: the toilet bowl decides last place";
  - the League suggestion leads with "Playoffs clinched" or "Out of the playoffs: last place N%".

### 8. Playoff weeks are hard-coded (low; not built)
- **What's wrong.** These all hard-code the Week 15–17 window and the 3-week length instead of reading `playoff_week_start` and the number of rounds:
  - `model.PLAYOFF_WEEKS` and `LAST_REG_WEEK`;
  - `bid_value.PLAYOFF_WEEKS` and `LAST_WEEK`;
  - `coming.PLAYOFF_WEEKS`, `trades.PLAYOFF_WEEKS` and `future.LAST_WEEK`;
  - `stakes.week_values` (the 3-week loop) and `league_block` (`range(start, start + 3)`).

  This league matches them, so nothing shows today. CLAUDE.md says never to hard-code league settings.
- **Fix.** One helper, `bracket.playoff_weeks(settings)`, that every module reads. Its value comes from `playoff_week_start`, `playoff_teams` (rounds) and `playoff_round_type`.

### 9. Smaller notes (low; not built)
- **What winning means in the toilet bowl.** A higher score is the good result in both brackets, so the matchup odds and stakes have the right sign. Nothing on the page says which bracket the game is in or what it decides, though. The Wrap says "won" for the higher score, while Sleeper records the toilet bowl's lower scorer as `w`. Page item below.
- **Toilet-bowl reseeding is unverified.** `league_sim.finish` reseeds the losers bracket like the winners bracket (`playoff_seed_type` 1). Check this against Sleeper's Week 16 losers bracket once its round-2 slots fill (last season: byes 6 and 7 met 8 and 11).
- **Two-week rounds aren't read.** With `playoff_round_type` 1 or 2, `bracket.round_of` returns `None` and Sleeper's matchups are kept. Not this league's format.
- **Place games are only half modelled.** The league sim doesn't model the 3rd- and 5th-place games. They decide no goal, and `bracket.py` marks them "place".

### Checked, no defect found
- **Keepers and the Draft board.** Keepers are unaffected. `draft_board.final_places` reads both brackets, and its mapping matches last season's rebuilt results: in the toilet bowl, the p1 game's `w` is last, p3's `w` is 10th and p5's `w` is 8th.
- **Ledger.** It freezes `board.matchup`; on a bye the entry is empty, and it doesn't crash.
- **Trades.** The tab respects `trade_deadline` (Week 12).
- **League boards.** Each team's inputs carry the brackets and the rewritten matchups, so every board gets its own `board.bracket`.

## Page changes for a later page job (`index.html` not touched)
1. **This week, no game.** When `board.bracket.now.state` is `bye`, `out` or `tbd`, show a card instead of an empty hero: "Bye in the toilet bowl: next game Week 16", "Your season is over", or "Week 16's opponent isn't set in Sleeper yet".
2. **This week, with a game.** Label the hero with the bracket and what the game decides, from `stakes` and `place`. For example: "Toilet bowl, round 1: the lower score moves on toward last place", or "5th-place game".
3. **League view.** It's hidden in playoff weeks today. Once item 1's bracket block exists, show standings, title and last-place odds, and the brackets.
4. **Team picker.** Records come from `league_odds` (`recordsOf`) and vanish in Weeks 15–17. Read them from the rosters' records (`teams.json`) instead.
5. **Future lineups and Coming weeks.** Show `future.no_game` and `coming.no_game` rows ("Week 17: no game, your season is over").
6. **Waivers.** `decidedLine` should read `plan.decided == "no_stakes"` with `plan.decided_why`. Today it falls through to "Some moves left out".
7. **Wrap.** A bye week has `result` null; show "Bye week" rather than a result.

## Tests run (numpy hidden)
- **New suite.** `tests.test_bracket` has 29 tests, all passing. Each fix's tests fail without it; this was checked by stashing the fix.
- **Existing suites, all passing.** `tests.test_sim`, `tests.test_odds_cover`, `tests.test_stakes`, `tests.test_suggestions`, `tests.test_future`, `tests.test_league_sim`, `tests.test_wrap`, `tests.test_ledger`, `tests.test_sched_view`, `tests.test_cards_absence`, `tests.test_offline`, `tests.test_league_boards`, `tests.test_wrap_live`, `tests.test_draft_board`, `tests.test_switch_board` and `tests.test_week_timing_j467`.
- **The full `OFFLINE_TESTS` list.** It ran once at the end. `tests.test_bracket` is added to it in `board.yml`.
- **Builds.** I did no live build. A fixture board built with brackets (playoff start moved to Week 5) produced `board.bracket`, with the right Future and Coming `no_game` rows and no warnings.
