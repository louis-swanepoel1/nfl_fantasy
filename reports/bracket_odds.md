# League odds in the playoff weeks (bracket odds), 13 Dec 2026

This fixes defect 1 of `reports/playoff_audit.md`. Before it, `league_sim.league_block` returned `None` from Week 15, so every playoff-week board lost several things:
- the League view and the picker's records;
- the claim now / wait / skip call (`stakes.weigh_plan` returned early);
- real bid weights (they assumed a 50% playoff chance);
- the keeper-stash drop costs.

## What it does
- **Simulation** (`scripts/bracket_odds.py`, called by `league_sim.bracket_block`). From `playoff_week_start`, `league_block` plays out the rest of both of Sleeper's brackets 10,000 times.
  - **Games already decided.** A game with `w` and `l` set is fixed. An earlier week's game that Sleeper hasn't processed yet is decided by that week's points: the higher score goes on in the winners bracket, the lower in the toilet bowl.
  - **Games still to play** use the regular season's machinery. That means `team_dist` for each roster, the form blend and the season-strength offset `TAU`, and `live_dist` for the week under way (with no blend and no offset).
  - **Slots** follow the bracket's `t1_from`/`t2_from` links. A slot with no team and no link is filled after the earlier round, as Sleeper does: the main path takes the teams that went on, and the place games take the teams that went out.
    - With `playoff_seed_type` 1 the slots are re-seeded: the best seed left plays the worst. In the toilet bowl the "best seed" is the worst record, because it holds the bye.
    - Otherwise the fixed bracket order applies (`league_sim._fixed_order`).
  - **Seeds** come from Sleeper's roster records (wins, ties half, then points for), with **division winners first**. This league has 3 divisions. The 2026 bracket gives roster 7 (17 wins) the 2nd seed's bye over roster 3 (19 wins), and in 2025 the three division winners held seeds 1–3. The seed order reproduces both of the 2026 brackets exactly.
- **Output per team** (the same keys as the regular block):
  - `title_prob` and `last_prob`;
  - `playoff_prob` and `bye_prob` (1 or 0);
  - standings as they are (`wins_now`, `losses_now`, `rank_now`);
  - `bracket` (`winners` or `losers`);
  - `week_goal` (the chance of playing a title game or a last-place game each remaining week).
- **Swings per team** (all of them, in one run). `playoff_swing` holds, per remaining week:
  - `p_play` and `win_prob`;
  - title and last-place odds with a win and with a loss, by the **exact counterfactual**: only that team's result flips, and the rest of its bracket is replayed on the same scores;
  - `p_title_game` and `p_last_game`;
  - the opponent, once it is certain.

  Other block fields: `swing` is `[]`, `path` is `None`, and `bracket` is `True`. `stakes.week_values` reads all of this unchanged, so `weigh_plan` now prices every move. `avoid_last` prices toilet-bowl pickups, and the title weight prices winners-bracket pickups.
- **Round 1 must be final.** The block follows the reviewer's `bracket.first_round_final`: while round 1 is still a projection (Week 14 not scored), there are no odds. `league_block` returns `None`, and the board warns "League odds wait for Sleeper to score Week 14 and set the brackets".
  - The regular-season simulation has no weeks left to run at that point, so it can't stand in.
  - A season that's over (past the last round) also has no block, as before.
- **Bid and drop weights.** In the playoff weeks, `waivers.my_playoff_prob` returns `{week: share}` (`stakes.bracket_week_shares`), where share = (title × P(title game) + avoid_last × P(last-place game)) / the largest goal weight. A bye, a place game and a season that's over count 0.
  - `bid_value.week_weights` takes that dict, at 1.5 × the share. `DropCost`, the rows' points, the `/wk` figures and `gain_ros` all read the same weights.
  - An eliminated team's weeks are all 0, so it has $0 a point. Its bids are its keeper dollars only, at `FUTURE_CAP` × FAAB, since FAAB buys nothing after the season.
  - The regular season is unchanged.
- **Weeks that decide nothing keep no move** (the reviewer's note). `stakes.dead_weeks` returns the later weeks with no title or last-place game. It reads `week_goal`, or `board.bracket.weeks` when there are no odds. `future_value` ignores gains in those weeks, both in `prune_plan` and on the waiver rows (`this_week_only`). `gain_ros` is already 0 there through the weights.
- **Keeper stashes.** Drops now also carry `last_cost`. In the playoff weeks the suggestion gate reads the title and last-place costs instead of the (settled) playoff cost.
- **Picker records.** `teams.json` rows carry `wins`, `losses`, `ties` and `record` from the rosters' settings (`league_boards.record_of`). The bracket block keeps `wins_now`/`losses_now` as well.
- **Suggestions.** In the League view, `suggestions.bracket_odds_item` gives one of:
  - "Title odds N%" in the winners bracket;
  - "Last place N%" in the toilet bowl, with this week's odds with a win and with a loss;
  - "Your season's goals are settled" when the team is out of both.

  Future lineups' playoff weeks carry the opponent and the last-place odds.
- **Data.** `build_board` keeps the playoff weeks' matchups so far in `matchups_by_week`. `schedule_from_matchups` still reads regular weeks only.

## Loser-advances reseeding
Sleeper's losers bracket has no links in round 2, so the round-2 slots are re-seeded. Last season's results (rebuilt from Weeks 15–17) are consistent with the rule: the worst record (7) met the best-record survivor (11), and 6 met 8.

For 2025's results, though, a fixed bracket would have paired them the same way, so the rule is consistent with the data but not proven. The code follows the links wherever they exist (the round-3 final and the 3rd-place game).

## Live check (fetched once, 13 Dec, Week 14 under way)
- **Setup.**
  - **Data:** this league's real brackets, rosters, records and Weeks 1–14 matchups.
  - **Pretend round 1:** played as if Week 15 had started, with `last_scored_leg` forced to 14.
  - **Player values:** the saved boards' own-model Week 15 values, with 165 players valued. The boards date from 1 Dec, so later pickups are missing.
- **Result.** It took 4.5 s for 10,000 draws with every team's view. All 12 teams have odds and a 3-week `playoff_swing`.
- **Owner (roster 11, toilet bowl, v 10 in Week 15).**
  - **Last place 13.8%; title 0%.**
  - **Week 15:** 48% to win, and last place 17% with a loss (0% with a win).
  - **Week 16:** last place 20% with a loss.
  - **Week 17:** a 52% chance of playing, and last place 54% with a loss.
  - **Bid weights:** 0.75, 0.39 and 0.21 for Weeks 15–17.
- **Others:**
  - **Title:** 8 22%, 7 19%, 2 16%, 9 16%, 3 14%, 5 13%.
  - **Last place:** 12 31%, 4 20%.
- These numbers will move once Week 14 is final and the boards have current values.

## Tests (numpy hidden)
- **New suite.** `tests/test_bracket_odds.py` has 24 tests, added to `OFFLINE_TESTS`. It covers:
  - each place's odds summing to 1;
  - the winners bracket's title gap and stake;
  - the toilet bowl, and its stake when `avoid_last` is 0;
  - a bye;
  - re-seeding against the fixed order, in both brackets;
  - from-links;
  - an eliminated team (place game, then out; weights 0; keeper dollars only);
  - the final week;
  - a week under way;
  - a week Sleeper hasn't processed;
  - no odds from a projected round 1;
  - dead weeks in `future_value` and `prune_plan`;
  - the division seed order;
  - picker records;
  - `weigh_plan` in a playoff week;
  - the board block for every team's view;
  - **the regular-season block byte-identical** (sha256 of the fixture block, recorded before the change).
- **Full run.** All 95 `OFFLINE_TESTS` suites ran once at the end, with 2,768 tests: OK, 78 skipped.

## Left
- **The regular-season simulation ignores divisions.** It seeds on wins and points for only. In Week 14 it gives the byes to 8 and 3, while Sleeper's are 8 and 7. Its playoff and bye odds for the last regular week are off for division winners. Fixing it would change regular-season numbers, so it is left for its own job; `bracket_odds.seed_order` is the rule to reuse.
- **Between Monday night and Sleeper scoring Week 14**, a Week 15 build has no league odds (see "Round 1 must be final").
- **Rounding.** Odds are rounded to 4 places, so their sum can read 0.9999 or 1.0001.
- **Speed.** About 4–5 s a build for the bracket block. The waivers' own copy runs at n = 2000 without views.

## Page changes needed (`index.html` not touched)
1. **League view.** Stop hiding it when `league_odds.bracket` is true. In that case:
   - show title and last-place odds and the bracket (`teams[].bracket`);
   - hide the Playoffs and Bye columns and tiles, or show them as settled;
   - read `playoff_swing` for this week's line ("Last place 17% with a loss, 0% with a win").
2. **Team picker.** `recordsOf` should read `teams.json` `record` (or `wins`/`losses`/`ties`) instead of `league_odds`.
3. **League menu line** (`mi-league`). In the playoffs, show "title N%" or "last place N%" instead of "playoffs 100%/0%".
4. **Keeper stash drop line.** In the playoffs, show `title_cost`/`last_cost` instead of `playoff_cost` ("no change to your playoff odds" is always true then).
5. **Waivers' bid note.** `bid_value.week_shares` replaces `playoff_prob` in the playoffs; the note text already says so.
6. **Trades** (line 2689) shows "N% playoffs" per team. In the playoffs, show the title or last-place odds, or nothing (the deadline has passed).
