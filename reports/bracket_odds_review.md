# Review: bracket odds (branch `claude/bracket-odds`), 13 Dec 2026

Scope: `git log origin/claude/playoff-audit..HEAD` (768854a, 9349070, ceb4203, 167e580, a417939). An independent check, not a re-read of `reports/bracket_odds.md`.

**Verdict: approve with one fix** (4aa59b3). Nothing blocks the Week 15 builds (Tue 15 Dec).

## What was checked, and how
- **Against Sleeper's real brackets** (fetched once, this league and last season's league).
  - **2026 (Week 14 under way).** `seed_order` gives division winners 8, 7, 9, then 3, 5, 2. That matches Sleeper's round 1 (3 v 5, 2 v 9, with 8 and 7 on byes). The toilet bowl is 10 v 11 and 1 v 6, with 4 and 12 on byes; that is CLAUDE.md's 7 v 10 and 8 v 9.
  - **2025, every game replayed.** I stripped the brackets to round 1 plus the byes and played them out with each real result. The simulation produced every one of Sleeper's later pairings in both brackets: winners 4 v 3 and 12 v 9 (re-seeded), the 5th-place game 10 v 2, and the final and 3rd-place game from the links. In the toilet bowl it produced 7 v 11, 6 v 8, the place game 1 v 5 and the final 7 v 8. It named the right champion (12) and the right last place (8, Sleeper's `w` of the losers final).
  - **Toilet-bowl re-seeding.** "Worst record left v best record left" can't be told apart from "best bye v worst survivor" in a 2-v-2 round: they give the same pairs. A mutation test confirms this (reversing the toilet rank changes nothing), so the rule holds for this league's shape either way.
  - **Seed tie-breaks.** These only order teams within a bracket, because membership comes from the brackets themselves. In 2025 the end-of-season `fpts` would have ranked roster 5 over 3, but the bracket's own membership kept 3, and the pairings still matched.
- **Loser-advances semantics.**
  - In the losers bracket the lower score goes on, both as Sleeper's link `w` and as `res[...][2]`.
  - Place games take the higher scorers.
  - The final's lower score is last.
  - A decided game keeps Sleeper's `w`/`l`. An unprocessed earlier week goes by its points.
- **`playoff_swing` against how it is consumed.**
  - The keys and meaning match `league_sim._extras`. "Win" means the higher score in both brackets (`games_of` → `hi`, and `force` uses the same meaning). Odds are conditional on playing, and `p_play` scales the slope in `stakes.week_values`.
  - The units are the same: slope × Δodds.
  - The new swing is an exact counterfactual. Only that team's result flips, the rest of its bracket is replayed on the same scores, and the extra draws come from a separate stream. The old swing conditioned on outcomes, so the new one is stricter, not different in kind.
- **Avoid-last direction.**
  - `week_values` sets `last = k × (last_if_lose − last_if_win)`. That is at least 0 in the toilet bowl, because losing moves you toward last.
  - So `utility = title·Δtitle + avoid_last·last` is positive for more points: no toilet-bowl team is pushed to lose.
  - `bracket_week_shares` is non-negative and clipped to 0–1.
  - Live 2026 check, roster 11, Week 15: `last_if_win` 0, `last_if_lose` 0.16, `week_values.last` > 0. A mutation that swaps `last_if_win` fails 4 tests.
- **Regular season unchanged.**
  - I ran the author's sha256 fixture test on the base branch's code (`origin/claude/playoff-audit`, without the `brackets` argument). It matches `REGULAR_SHA`, so the block is byte-identical.
  - Every new path is gated on `week >= playoff_week_start` or on a dict `p_po`.
  - The one regular-season difference on the board is a new `drop.last_cost` field on keeper-stash rows. It is display-only, and the gate still reads `playoff_cost`.
- **Every member's board.**
  - `bracket_block` builds every team's view in one run, and `league_view` slices it.
  - Waivers' `my_playoff_prob` has `week_goal` for every team, whatever the views.
- **Determinism and cost.**
  - The simulation uses seeded `random.Random(seed)` with int roster ids. Sets are sorted before any ordered use.
  - The same output hash came back under `PYTHONHASHSEED` 0, 1 and 12345.
  - 10,000 draws with all 12 views took 4.0–4.2 s in Week 15 and 2.9 s in Week 16. Standard library only.
- **Tests are real.** Each of these mutations fails the new suite:
  - re-seeding best v best;
  - the toilet bowl's higher score advancing;
  - no division seeding;
  - dead weeks counted;
  - no eliminated keeper cap;
  - the `last_if_win` swap.

## Findings, ranked
1. **Fixed (low): "Title odds 0%" for a team out of the title race.** `suggestions.bracket_odds_item` showed this for a winners-bracket team after a round-1 loss (it then plays only the 5th-place game). It now gives the same "Your season's goals are settled" line as a toilet-bowl team that escaped. Commit 4aa59b3, with 3 tests in `tests/test_bracket_odds.py` (`LeagueSuggestion`). One of them fails without the fix.
2. **Low, not fixed (design): an eliminated team's keeper bids are flat.** Every keeper candidate with any `future_pts` > 0 gets the full `FUTURE_CAP` × FAAB (`bid_value.importance`, `dpp == 0`). A pickup adding 0.1 keeper points is then valued the same as one adding 30, so claims can't be ranked by keeper value. FAAB is worthless after the season, so spending it is right, but the cap could scale with `future_pts` (for example against the best candidate's). This is the owner's call, so I didn't change it.
3. **Low, not fixed: the report's round-1 warning never fires in the real pipeline.** The report says the board warns "League odds wait for Sleeper to score Week 14". But `build_board.playoff_matchups` clears `inp.brackets` while round 1 is a projection, and `model.build_board` only warns when `inp.brackets` is set. Nothing is lost for the user: `bracket.apply`'s note ("Week 15's playoff games aren't final in Sleeper yet") already explains the empty League view. The report's claim is wrong, though, and the extra warning is dead code.
4. **Low, not fixed: two simulations of the same state.** The board's league odds (n = 10,000) and waivers' copy (n = 2,000, its own `week_goal`) can disagree on a week whose goal chance is tiny: 0 in one and a few draws in the other. If that happens, `stakes.dead_weeks` (from the board) and the waiver rows' `dead_wks` (from waivers) could differ for that week. The regular season has the same split, so this isn't new.
5. **Note: counterfactuals for earlier rounds are wasted work.** They are computed for rounds before this week but never output. They only cost time when an earlier week isn't processed yet, because otherwise the games are fixed and skipped.
6. **Note: the report's claim about the losers bracket is only partly established.** The 2025 data can't distinguish the re-seed rule from a fixed bracket, and as noted above both rules give the same pairs for this shape. So the claim is only ever exercised in that equivalent form.

## Tests run (numpy hidden; one process at a time)
- `tests.test_bracket_odds` (27, including the 3 new), `test_bracket`, `test_league_sim`, `test_stakes`, `test_suggestions`, `test_future`, `test_keeper_stash` and `test_league_boards`: 232 tests, OK (1 skipped).
- `test_waiver_rules`, `test_waiver_streams`, `test_waivers_qb` and `test_league_points`: 150 tests, OK.
- `test_waivers_plays` and `test_keepers`: 98 tests, OK.
- `test_offline`: 138 tests, OK.
- **Not run:**
  - `tests.test_waivers`: a separate CI step with live data, which ran past the 10-minute limit here.
  - The full `OFFLINE_TESTS` set: the author ran it.
