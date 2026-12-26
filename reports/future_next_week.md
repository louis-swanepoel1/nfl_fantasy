# Next week on this week's model, and a better line estimate

Owner, 26 Dec 2026: "Today's method + lean + 2 tests". Two follow-up tests of `reports/future_same_model.md`, both
registered before any score (`reports/registry/future_next_week.jsonl`, commit dc8b817d).

## Result

_(Task 3 writes the result-first summary here.)_

## Test A: next week only

**Question.** Use this week's served recipe for NEXT week (+1) only, keep today's method for the weeks after it.

**Answer. WR passes (small-win path). TE passes (sound path) but barely moves a number. RB fails. Nothing was built,
wired or switched.**

Scored on 16,493 next-week player-weeks (2021-26, builds of Weeks 3-15), every variant on the same rows; the sums on
21,215 player-builds. "+" means better than what the board serves today. z is the gain in standard errors (the
rule's bars: below -1 is "worse beyond noise", below -2 "clearly worse").

### Miss size and close calls, all three positions

- **Miss size** (average miss on next week's shown number): **0.14% smaller** (z 1.8). By season: 2021 +0.12%,
  2022 +0.10%, 2023 +0.15%, 2024 -0.01%, 2025 +0.17%, 2026 +0.39%. Better or level in all six, none clearly
  better on its own. Starters level (-0.02%, z -0.2); the gain is in the rest (+0.22%, z 2.5).
- **Close calls** (two players within 10% of each other, same position and week: who scores more): **right 0.59
  points more often** (52.25% against 51.67%; z 2.2). Better in all six seasons, clearly in 2022. Among starters
  -0.37 points (z -0.9).
- **Five-week sum** (the sums waivers, drops and trades read; only next week's number changed): **0.10% more
  accurate** (z 2.5); better in all six seasons. Starters level (+0.01%, z 0.2).

| Cut | Rows | Miss size, next week (median) | Close calls right | Five-week sum (mean) | Next week alone, mean basis |
|---|---|---|---|---|---|
| **All three** | 16,493 | +0.14% (z 1.81) | +0.59 pts (z 2.18) | +0.10% (z 2.46) | +0.35% (z 4.58) |
| 2021 | 3,019 | +0.12% (z 0.70) | +1.30 pts (z 1.76) | +0.05% (z 0.54) | +0.09% (z 0.52) |
| 2022 | 3,007 | +0.10% (z 0.58) | +1.28 pts (z 2.50) | +0.02% (z 0.22) | +0.20% (z 1.14) |
| 2023 | 2,940 | +0.15% (z 0.85) | +0.31 pts (z 0.44) | +0.18% (z 2.12) | +0.53% (z 2.86) |
| 2024 | 2,859 | -0.01% (z -0.09) | +0.02 pts (z 0.04) | +0.09% (z 0.94) | +0.31% (z 1.68) |
| 2025 | 2,963 | +0.17% (z 0.88) | +0.21 pts (z 0.38) | +0.11% (z 1.07) | +0.48% (z 2.39) |
| 2026 | 1,705 | +0.39% (z 1.80) | +0.38 pts (z 0.35) | +0.15% (z 1.62) | +0.63% (z 3.00) |
| Built Weeks 3-6 | 5,459 | +0.18% (z 1.36) | +0.88 pts (z 2.16) | +0.12% (z 2.18) | |
| Built Weeks 7-12 | 7,409 | +0.19% (z 1.74) | +0.41 pts (z 0.83) | +0.13% (z 2.96) | |
| Built Weeks 13-15 | 3,625 | -0.04% (z -0.23) | +0.47 pts (z 1.10) | -0.06% (z -0.57) | |
| Starters (top 24) | 4,196 | -0.02% (z -0.15) | -0.37 pts (z -0.85) | +0.01% (z 0.18) | -0.06% (z -0.43) |

RB here is on version 20 (below). 2026 is one season among six, not the final call.

### By position

| Position | Rows | Miss size | Close calls | Five-week sum | Starters: miss size / close calls / sum |
|---|---|---|---|---|---|
| **WR** | 7,943 | **+0.34% (z 3.67)** | **+0.99 pts (z 2.51)** | **+0.22% (z 4.32)** | +0.32% (z 1.82) / +0.55 pts (z 0.79) / +0.27% (z 3.23) |
| **TE** | 3,684 | +0.01% (z 0.19) | +0.26 pts (z 0.79) | -0.01% (z -0.61) | +0.02% (z 0.30) / +0.03 pts (z 0.07) / -0.03% (z -0.78) |
| **RB** (version 20) | 4,866 | -0.11% (z -0.60) | -0.36 pts (z -0.61) | -0.03% (z -0.29) | **-0.40% (z -1.21)** / **-1.79 pts (z -2.10)** / **-0.20% (z -1.27)** |

Season by season (miss size | close calls | five-week sum):

| Season | WR | TE | RB (version 20) |
|---|---|---|---|
| 2021 | +0.39% (z 1.46) \| +1.89 (z 1.97) \| +0.14% (z 1.02) | +0.12% (z 1.38) \| +0.41 (z 0.55) \| +0.03% (z 0.84) | -0.30% (z -0.83) \| +0.18 (z 0.15) \| -0.07% (z -0.46) |
| 2022 | +0.44% (z 2.18) \| +2.26 (z 2.31) \| +0.04% (z 0.35) | -0.08% (z -0.89) \| -1.31 (z -2.36) \| -0.04% (z -0.73) | -0.32% (z -0.67) \| +0.21 (z 0.11) \| +0.03% (z 0.11) |
| 2023 | +0.44% (z 2.30) \| +0.89 (z 0.77) \| +0.33% (z 2.80) | -0.03% (z -0.30) \| +0.53 (z 0.60) \| +0.01% (z 0.24) | -0.24% (z -0.50) \| -1.40 (z -1.03) \| +0.03% (z 0.14) |
| 2024 | +0.12% (z 0.55) \| +0.26 (z 0.35) \| +0.18% (z 1.65) | -0.01% (z -0.10) \| +0.43 (z 0.46) \| -0.11% (z -1.39) | -0.23% (z -0.48) \| -0.79 (z -0.76) \| +0.07% (z 0.31) |
| 2025 | +0.22% (z 0.97) \| +0.17 (z 0.20) \| +0.31% (z 2.50) | +0.14% (z 1.29) \| +0.36 (z 0.53) \| +0.06% (z 1.02) | +0.12% (z 0.25) \| +0.23 (z 0.19) \| -0.17% (z -0.67) |
| 2026 | +0.51% (z 1.91) \| +0.50 (z 0.39) \| +0.39% (z 2.47) | -0.16% (z -1.09) \| +1.82 (z 1.59) \| -0.11% (z -1.73) | +0.53% (z 1.08) \| -0.83 (z -0.33) \| -0.04% (z -0.17) |

- **WR** is better on miss size in all six seasons (clearly in 2022 and 2023), on close calls in all six, on the
  sums in all six. Built Weeks 3-6 +0.36%, 7-12 +0.45%, 13-15 +0.10%.
- **TE** is level everywhere. One season cell is below -2 (2022 close calls, z -2.4, on 1,143 pairs); the rule's
  season check reads miss size, where no TE season is below -1.1. Only 1% of TE next-week numbers move by half a
  point or more, so a pass changes almost nothing a manager would see.
- **RB** is level overall but worse where it matters: top-24 backs' miss size -0.40% (z -1.2), their close calls
  -1.79 points (z -2.1), their sums -0.20% (z -1.3). No season is below -2 on miss size. Built Weeks 13-15 is the
  weakest band (-0.28%, sums -0.38%, z -1.5).
- **What changes at each position.** At WR and TE this week's rank-free recipe already IS the next-week recipe, so
  the candidate only adds the two layers that today run on this week's row alone: the QB-change lean and
  triggered recency (rain cannot apply: a next-week row has no forecast). At WR 17% of next-week numbers move by
  half a point or more (median move 0.21). At RB the recipe itself changes (the full stack in place of the
  simple blend) and the high-line lift comes on: 38% of numbers move by half a point or more, 54% of starters'.

### The verdict, per position (the registered rule: all four bars)

| Position | (a) `protocol.verdict` on miss size | (b) a season below z -2 | (c) close calls pooled z ≥ -1 | (d) sums pooled and starters z ≥ -1 | Result |
|---|---|---|---|---|---|
| **WR** | adopts, **small-win path**: pooled +0.35% (z 3.76, seasons weighted equally), won or tied 6 of 6, starters z 1.82; short of the 2-SE path only on size (under 0.5%) | none | z 2.51: pass | z 4.32 and 3.23: pass | **PASS** |
| **TE** | adopts, **sound path**: pooled -0.00% (z -0.07), starters z 0.30 | none | z 0.79: pass | z -0.61 and -0.78: pass | **PASS** (level) |
| **RB** (version 20) | **no path**: pooled -0.06% (z -0.31); the sound path is closed by "worse on the rows it targets" (starters z -1.21) | none | z -0.61: pass | pooled z -0.29 pass, **starters z -1.27: fail** | **FAIL** on (a) and (d) |
| All three | adopts, small-win path: pooled +0.15% (z 2.02), 6 of 6, starters z -0.15 | none | z 2.18: pass | z 2.46 and 0.18: pass | PASS (reported; wiring follows the positions) |

- **Expected realised gain** (`protocol.REALISED`, small win × 0.15): WR about **+0.05%** of next week's miss size;
  all three +0.02%; TE 0.
- The all-three pass rests on WR and sits on the 2-SE line (z 2.02 with RB on version 20, 1.99 with RB on version
  19, where it adopts by the sound path instead). It is not a reason to wire RB.
- **What a pass allows:** WR, and TE if wanted, may be wired behind an OFF switch. This test turns nothing on. RB
  keeps today's next-week number.
- The no-change control scores exactly 0 on all three losses, and weeks +2 to +5 of the candidate equal the
  control's to the last digit.
- **The study's week +1 cell reproduces** on the stored (version-19) values: +0.13% (z 1.78), close calls +0.55
  points (z 2.02), 16,493 rows; that week's mean-basis number +0.35% (z 4.6 here with game clusters; the study's
  4.2 clustered by team-season).

### The version statement

- `own_model.FIELDS_VERSION` is **20** on main. `claude/wr-carryover-share` has **not** merged, so it is not 21.
  When it merges WR changes and this WR result must be re-run on version 21 before any switch-on.
- Version 20 changed RB only. Checked column by column between the version-19 and version-20 matrix stores: of
  1,811 store columns and 60 champion columns, exactly two RB columns differ (`vol`, `vacated`), plus the
  champion's own number. **WR and TE stand on the stored values** (the frame with RB re-made gives WR and TE to
  the last digit: largest difference 0.0).
- **RB was re-made on version 20** (`scripts/dev/futurenext/rb_v20.py`, 24 minutes on 4 CPUs): the Blend refitted
  at all 78 RB origins in the version-20 arm of `reports/rb_split_on.md` (code 438a9a21, its own matrices), and
  next week, the neutral game and this week's recipe at +1 scored through `blend_live.healthy`. No row rebuild was
  needed: a next-week row takes every champion column from week w0's matrix row, and the store columns and the
  game are version-free. All 7,996 RB player-builds have a version-20 number; the graded rows are the same 72,151.
  Version 20 moved RB's next-week number by 0.10 points on average (largest 0.76) and changed the starter flag on 188 graded rows.
- **RB's verdict is on version 20 and it counts: FAIL.** On version 19 it reads the same (below).
- Two stated stand-ins in the RB re-make, the same on both sides of the test: own_model's own later-week numbers
  (the control's 30% share in weeks +2 to +5) are the version-19 ones, and week w0's level, used only when a
  player has no next-week number, is today's family's in 2025.

### Every variant

| Variant | What | Result |
|---|---|---|
| `this_week_recipe_at_plus1` (primary) | the tables above | WR PASS (small win), TE PASS (sound), RB FAIL; all three PASS |
| `plus1_on_lean_base` | the same swap on top of the held 30% median lean for weeks +2 to +5 | The three registered losses are identical by construction: at +1 the lean and today's number are the same, and the lean never touches the mean basis. The one number that reads the base, the five-week sum on the shown (median) basis: +0.08% (z 2.2) on the lean base against +0.16% (z 4.5) on today's; WR +0.13% (z 2.8) against +0.21%. The result does not depend on which later-week method is live. |
| `plus1_recipe_only` | this week's recipe at +1 with today's layers | RB (version 20): miss size -0.02% (z -0.1), close calls -0.27 points (z -0.4), sums +0.02%, starters -0.23% (z -0.8). WR and TE exactly 0 (largest difference 0.0). So RB's stack alone is level overall and carries over half of the starter loss (-0.23% of -0.40%); the layers carry the rest. |
| `plus1_rb_nested_family` | RB 2025 only (876 rows), the stored family | Stored family -0.02% against today's number, today's family +0.12% on the same rows; the stored family is 0.14% worse than today's (z -1.4), close calls -0.65 points. Using today's family did not hide a better result. |
| `plus1_estimated_line` | next week on the build's own estimated line | **Not run.** Week +1 rows on the estimated line were never made (the frame's start at +2) and no per-origin export is stored: it needs the +1 rows re-gamed for 78 origins and a refit of all 234 position-origins (about 97 minutes of process time). |
| `plus1_rb_v19` | RB on the stored version-19 values | Miss size -0.13% (z -0.69), close calls -0.54 points (z -1.01), sums -0.03% (z -0.37); starters -0.34% (z -1.03), sums -0.17% (z -1.10). FAIL on (a), (c) and (d). Beside version 20: -0.11%, -0.36 points, -0.03%. Same answer. |

### Limits

- The frame's (see `reports/future_same_model.md`): today's RB family in every season; the export's own champion
  stands in for own_model's live number; the next-week row carries the closing line where a midweek build has an
  earlier line. `plus1_estimated_line`, which would say how much of the gain needs a posted line, was not run.
- A WR switch-on changes what the board shows for next week only: Future lineups' first tab and the first term of
  every rest-of-season sum. Weeks after next keep today's method, which still reads today's next-week number
  as registered (the candidate changed week +1 only); a build that fed the new number into those weeks would be
  a different candidate, not tested here.

## WR five-week sums

Descriptive, decides nothing (`score_a.py trace` and `rowdiff`; numbers in `reports/future_next_week.json` under
`wr_trace`). The study found that this week's model on each week's own game runs high at WR on the mean basis:
+0.36 points a week over actual against today's +0.11. On weeks +2 to +5 alone (26,793 WR rows) it is **+0.41
against +0.08: a gap of 0.34**.

**Finding: the gap comes from the future row's weather, not from the recipe, the layers, the line or the mean
construction. Every week +2 to +5 row carries wind 0 and cold 0 ("no forecast"), which the model reads as a dome
game.**

The gap, step by step from today's number to the own-game number (mean basis, same rows):

| Step | Change in level |
|---|---|
| Take out the control's 30% own-model share (leaves 0.5 × next week + 0.5 × neutral game, the Blend alone) | +0.04 |
| This week's layers on those same two rows (next week's row -0.02, neutral row -0.01) | -0.03 |
| **Each week's own row in place of the next-week / neutral pair** | **+0.33** (closing line: +0.31) |
| Total | +0.34 |

- **Not the layers.** On the next-week and neutral rows this week's recipe runs slightly LOWER than today's (+0.14
  against +0.19; +0.03 against +0.04). At week +1 the own-game number is lower than today's too (+0.17 against
  +0.21). The gap is the same with the base share at 0.30 (+0.33), 0.30-0.35 (+0.33) or above 0.35 (+0.41), and
  with the recency trigger fired (+0.31) or not (+0.34). WR has no high-line lift.
- **Not the line.** Closing lines give +0.31 of the +0.33.
- **Not mainly the mean construction** (mean = unshifted blend + champion mean - champion median). The same step
  is +0.20 on the median basis; the mean runs another 0.12 above it on a future row (mean minus median 1.65
  against 1.53). So about 0.20 is the level of the row itself and 0.12 is the mean pieces widening on it.
- **Not distance.** It is a step at week +2, not a slope: +1 0.17, +2 0.39, +3 0.44, +4 0.42, +5 0.38. Weeks +2 to
  +5 are the rows the frame built; week +1 is the old frame's next-week row.
- **Not the frozen statuses.** Today's next-week row carries no statuses either, and the week +1 number with the
  same empty columns does not run high. The teammate-out triggers cannot fire at +1 either.
- **What does differ between a week +1 row and a week +2 row** of the same 824 WR player-builds (six origins,
  1,742 columns): 1,135 columns are identical; no player column moves by 0.05 SD or more. What moves is the game:
  the opponent's columns (a different opponent, no direction), the line (average spread 5.1 at +1, 3.2 estimated),
  and the weather: **wind averages 5.6 at +1 and is 0 on every future row**, cold is 0, rain and the two
  win-probability columns are empty.
- **Wind carries it.** On week +1 rows, where the game's wind is real, this week's recipe on the own game minus
  the same recipe on a neutral game (mean basis):

| Wind of the game | WR rows | Own game minus neutral | Today's recipe, the same |
|---|---|---|---|
| 0 (dome or calm) | 2,631 (33%) | **+0.52** | +0.52 |
| 0-5 | 1,367 | +0.14 | +0.16 |
| 5-10 | 2,423 | +0.00 | +0.04 |
| 10+ | 1,522 | -0.38 | -0.31 |
| All | 7,943 | +0.12 | +0.15 |

  A wind-0 row reads +0.52 over neutral where the average real game reads +0.12. Putting wind 0 on every row
  therefore predicts a rise of about **+0.46** over the next-week / neutral pair (0.52 - 0.5 × 0.12), against the
  **+0.33** measured. It is an upper reading: wind-0 games also have 0.65 more implied points, which the future
  rows price separately. The same sum gives RB +0.21 (measured +0.12) and TE +0.24 (measured +0.16): the order
  across positions matches. Today's recipe has the same wind response, so it is the input, not a layer.
- **Not isolated exactly from the stored values.** The run that would: re-score the +2 to +5 rows with wind and
  cold set as the neutral row sets them, or from the stadium's roof and climate normal (the store has both),
  same refits (WR about 36 minutes of process time, no row rebuild), and read the level and the five-week sum
  again. Expected: WR's level back near today's, and most of the level half of the sum loss (the study put
  level at about half of -1.60%) recovered.
- **For Test B:** its control and candidate are both own-game numbers with wind 0, so the comparison is fair, but
  both sides run high by the amounts above; a line estimate cannot fix that.
