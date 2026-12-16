# Review: playoff waivers put this week first (16 Dec 2026)

Branch `claude/playoff-week-first` (a7d6df4, f95faab), reviewed against origin/main; build report
`playoff_week_first.md`.

**Verdict: adopt, with the one fix below (committed with tests).**

## 1. The DEF truth (Chiefs vs Buccaneers, Week 15)

Our DEF model, owner's board and every Week 15 build in the ledger (15 Dec 08:15 UTC to 16 Dec 00:51 UTC):

| | Week 15 opp | This week (median, shown) | Mean (sums) | Wk 16 | Wk 17 |
|---|---|---|---|---|---|
| Chiefs (free agent) | NE (25th) | 11.1 to 11.3 | 12.3 to 12.5 | SF (2nd toughest) | @LAC (21st) |
| Buccaneers (mine) | NO (29th) | 8.7 to 8.8 | 9.9 to 10.0 | @ATL (30th), 8.9 mean | LAR (16th), 7.5 |

- **The Chiefs are better this week in every build: +2.5 on the median.** The owner's premise
  ("they only have a better game in the last week") does not match our numbers. Week 16 is where the
  Bucs are better (SF vs ATL). The build report's claim that "the board the owner saw had the Bucs
  ahead" is wrong. Every published build had KC ahead, and I've corrected that line in the report.
- **What misled him was the card's line, not the values.** "No stream of Chiefs at DEF: only -0.5 (-0.4
  to -0.7 across builds) this week over Chiefs, the switch claimed above it" did not compare the Chiefs
  with anyone. In `claim_plan` the stream list leaves out the switch's own player. `best_gain` was the
  *next* stream (Packers 10.7) minus the Chiefs (11.2, `base_week`) = -0.5. But the line is named after
  the stream advice `st`, which is the Chiefs. So it was a mislabel, and it read as "Chiefs worse this
  week". Next to it, the switch said "rest of season", which made a this-week gain look like a long-term
  bet. The branch removes the line in both places: `kdef_advice_from_plan` and the plan's
  `stream_off`/skipped. The switch's why now says "In the games that count".
- The values are consistent. The card and the suggestion read the median this-week number (11.2 vs 8.7,
  "+2.5 this week"). The switch's average reads `ros.weekly`, which is the mean (TB Week 15 is 9.9), as
  the rule "sums use the mean" requires. After the change: 10.3 vs 9.2 in the games that count.

## 2. Weights

- There is one weight function. `bid_value.week_weights(wk, stakes.bracket_week_shares(week_goal))` is
  the same table bids use. `goal_avg` and `DropCost` read `wts` from `waivers.build`.
- Toilet-bowl owner (live): shares 0.5 / 0.26 / 0.14, so weights 0.75 / 0.39 / 0.21. That is
  P(last-place-path game) × avoid_last over the top goal weight: Week 16 only after a loss (52%), Week 17
  only after two losses. A title team alive later keeps its later weeks (tested).
- Dead weeks (bye, place game, out, season over) count 0. This week is at its full table weight.
- Regular season is unchanged: `p_po` is a float there, so `goal_weeks` is False (tested).

## 3. DropCost

- **This week's starter:** never a candidate, and the last drop for any add (`playoff_starter` is first
  in `key`). Tested on the McConkey case: he leads Etienne by 0.1 this week and trails him later.
- **Already played:** locked, so his points are banked. He costs nothing this week and is no
  playoff starter (new test).
- **Bench player:** costs only the weeks after this one unless the pickup plays now. A pickup who can't
  play this week doesn't win this week back (tested).
- **QB:** priced by the same key. A starting QB is the last drop, and a backup QB is bench.
- **K/DEF spare:** `from_week` reads `weekly_over_kept` through `goal_avg`.
- **Stream drop:** `bench_drop` reads `start_weeks`, so it never takes this week's starter.
- **Keepers:** the keeper loss is unchanged (`kl` is added to the cost). Possible keepers are filtered
  before DropCost (`is_possible_keeper`), which the branch doesn't touch.

## 4. Every team

- **Fixed (blocking for the seeds with a bracket bye):** `playoff_starter` ignored this week's weight.
  A team on a bracket bye this week, or a team that is eliminated or whose season is over (every week
  weighs 0), would have kept this week's lineup off the drop list and ranked those players last, though
  their week decides nothing. It now requires `wt[wk] > 0`. Test: `BracketByeWeek`.
- Eliminated or season over: every `goal_avg` is 0. No switch, no add over the 0.5 bar, and the rows'
  rest of season shows 0. That matches "an eliminated team bids only for keeper value".
- Other members' boards: `my_playoff_prob` is per roster on the shared Ctx, so each board reads its own
  shares.

## 5. Tests

- `tests/test_playoff_week_first.py` now has 11 tests. Added:
  - the plan's skipped list has no "Stream Chiefs not claimed" when the switch claims the Chiefs;
  - a bracket bye and a dead season (no playoff starter);
  - a kicked-off starter is banked.
- Mutation run: each of these makes a test fail:
  - dropping the skipped-note guard;
  - dropping the this-week weight check;
  - flattening `goal_avg`'s weights;
  - dropping this week from the playoff DropCost.

## Open (not blocking)

- The suggestion still says "+1.0 a week rest of season" (in `suggestions.py`) where the card says "in
  the games that count". This is a wording mismatch only, since the number is the weighted one.
- The card's this-week number is the median while the switch's average uses means. This follows the
  rules, but the two can look inconsistent side by side (8.7 shown vs 9.9 inside the average).
