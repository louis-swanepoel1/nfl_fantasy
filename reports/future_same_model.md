# Future weeks on this week's model

Owner, 25 Dec 2026: "Future weeks should use the same model that is used for 'this week'".

## Result

**Running this week's model on each future week's own game is less accurate than what the board serves today. It fails
the pre-registered rule at RB, WR and TE. Nothing was built and nothing live changed.**

Scored on 72,151 player-weeks (2021-26, builds of Weeks 3-15, the five weeks after each build), every variant on the
same rows; 11 rows without a primary number were dropped for all. "+" means better than today. z is the gain in
standard errors (below -1 is "worse beyond noise" in the rule; below -2 is clearly worse).

- **Miss size** (average miss per player-week, the shown number): **0.12% bigger** (z -1.5). Starters 0.22% bigger
  (z -1.3). Season by season: 2021 -0.32%, 2022 -0.04%, 2023 +0.04%, 2024 -0.03%, 2025 -0.13%, 2026 -0.33%; no season
  is clearly worse on its own, none is clearly better.
- **Close calls** (two players within 10% of each other, same position and week: who scores more): **right 0.46
  points more often** (52.12% against 51.66%; z 2.0). Better in five seasons, level in 2026. Among starters level
  (+0.12 points, z 0.3).
- **Five-week sum** (the sums the waiver, drop and trade numbers read; the stand-in for rest of season): **1.60%
  less accurate** (z -6.9); starters 1.10% less (z -2.9). Worse in all six seasons, clearly in four.
- **By position.** RB is worse on everything: miss size -0.57% (z -2.7), close calls -0.71 points, sums -1.57%.
  WR is level on miss size (+0.07%) and better on close calls (+0.82 points, z 2.6), but its sums are 2.06% less
  accurate (z -6.3). TE is level to slightly better on miss size (+0.13%) and close calls (+0.84 points, z 1.8); its
  sums are 0.45% less accurate (z -1.6).
- **By week ahead.** Next week (+1) is the one place it helps: miss size +0.13% (z 1.8), close calls +0.55 points
  (z 2.0), that week's mean-basis number +0.35% (z 4.2); at WR +0.34% (z 3.7). Weeks +2 and +3: -0.17% (z -1.6).
  Weeks +4 and +5: -0.22% (z -1.8); RB there -0.99% (z -3.3), the one cell below -2 (the closing-lines diagnostic
  covers it: with real lines RB is +0.35%).

| Cut | Rows | Miss size (weekly MAE, median) | Close calls right | Five-week sum (mean) |
|---|---|---|---|---|
| **Pooled** | 72151 | -0.12% (z -1.46) | +0.46 pts (z 2.01) | -1.60% (z -6.86) |
| 2021 | 13220 | -0.32% (z -1.62) | +0.44 pts (z 0.65) | -2.25% (z -3.76) |
| 2022 | 13019 | -0.04% (z -0.26) | +0.56 pts (z 1.1) | -1.66% (z -3.26) |
| 2023 | 13124 | +0.04% (z 0.23) | +0.69 pts (z 1.22) | -1.84% (z -4.44) |
| 2024 | 12735 | -0.03% (z -0.12) | +0.34 pts (z 0.66) | -0.92% (z -1.71) |
| 2025 | 13033 | -0.13% (z -0.6) | +0.55 pts (z 1.32) | -2.00% (z -2.77) |
| 2026 | 7020 | -0.33% (z -1.3) | -0.00 pts (z -0.0) | -0.36% (z -0.84) |
| RB | 21246 | -0.57% (z -2.72) | -0.71 pts (z -1.56) | -1.57% (z -3.72) |
| WR | 34736 | +0.07% (z 0.7) | +0.82 pts (z 2.59) | -2.06% (z -6.31) |
| TE | 16169 | +0.13% (z 1.09) | +0.84 pts (z 1.82) | -0.45% (z -1.62) |
| Starters (top 24) | 18497 | -0.22% (z -1.34) | +0.12 pts (z 0.29) | -1.10% (z -2.86) |
| Starters RB | 6221 | -0.94% (z -2.32) | -1.11 pts (z -1.4) | -1.63% (z -2.14) |
| Starters WR | 6095 | +0.11% (z 0.64) | +0.44 pts (z 0.76) | -1.25% (z -2.0) |
| Starters TE | 6181 | +0.28% (z 1.63) | +1.29 pts (z 2.24) | -0.19% (z -0.44) |
| Week +1 | 16493 | +0.13% (z 1.78) | +0.55 pts (z 2.02) | +0.35% (z 4.24) |
| Weeks +2, +3 | 30794 | -0.17% (z -1.6) | +0.11 pts (z 0.39) | – |
| Weeks +4, +5 | 24864 | -0.22% (z -1.82) | +0.85 pts (z 2.28) | – |
| Built Weeks 3-6 | 25671 | -0.17% (z -1.27) | +0.31 pts (z 0.86) | -1.99% (z -5.3) |
| Built Weeks 7-12 | 35540 | -0.06% (z -0.58) | +0.55 pts (z 1.73) | -1.50% (z -5.09) |
| Built Weeks 13-15 | 10940 | -0.21% (z -1.31) | +0.57 pts (z 1.48) | -1.07% (z -2.85) |

The "Week +1" five-week-sum cell is that single week on the mean basis (post hoc, descriptive). Clusters are games.

### Per position, by week ahead and by season

| Position | Cut | Week +1 | Weeks +2, +3 | Weeks +4, +5 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| RB | miss size | -0.13% (z -0.69) | -0.45% (z -1.69) | -0.99% (z -3.32) | -1.12% (z -2.6) | -0.42% (z -0.95) | -0.50% (z -1.09) | -0.20% (z -0.35) | -0.68% (z -1.36) | -0.34% (z -0.46) |
| RB | close calls | -0.54 pts (z -1.01) | -0.83 pts (z -1.27) | -0.69 pts (z -1.15) | -0.50 pts (z -0.79) | +0.94 pts (z 1.04) | -1.25 pts (z -1.47) | -0.11 pts (z -0.11) | -2.58 pts (z -1.6) | -1.17 pts (z -0.84) |
| RB | five-week sum | – | – | – | -1.70% (z -1.83) | -2.62% (z -2.39) | -2.10% (z -2.03) | -0.84% (z -0.93) | -1.80% (z -1.56) | +0.61% (z 0.63) |
| WR | miss size | +0.34% (z 3.67) | -0.09% (z -0.72) | +0.09% (z 0.62) | -0.04% (z -0.13) | +0.10% (z 0.48) | +0.33% (z 1.8) | +0.04% (z 0.18) | +0.08% (z 0.35) | -0.23% (z -0.84) |
| WR | close calls | +0.99 pts (z 2.51) | +0.31 pts (z 0.82) | +1.34 pts (z 2.6) | +0.78 pts (z 0.81) | +0.42 pts (z 0.68) | +1.46 pts (z 2.2) | +0.21 pts (z 0.27) | +1.45 pts (z 2.18) | +0.27 pts (z 0.27) |
| WR | five-week sum | – | – | – | -3.14% (z -3.7) | -1.35% (z -1.86) | -2.30% (z -3.88) | -1.23% (z -1.73) | -2.91% (z -3.07) | -0.71% (z -0.86) |
| TE | miss size | +0.01% (z 0.19) | +0.08% (z 0.52) | +0.26% (z 1.43) | +0.35% (z 1.26) | +0.26% (z 0.87) | +0.08% (z 0.34) | +0.08% (z 0.32) | +0.27% (z 0.87) | -0.61% (z -1.62) |
| TE | close calls | +0.26 pts (z 0.79) | +0.91 pts (z 1.19) | +1.17 pts (z 1.52) | +0.39 pts (z 0.36) | +0.51 pts (z 0.44) | +0.15 pts (z 0.23) | +2.07 pts (z 1.47) | +1.19 pts (z 1.07) | +0.36 pts (z 0.35) |
| TE | five-week sum | – | – | – | -0.78% (z -1.31) | -0.57% (z -0.88) | -0.15% (z -0.25) | -0.23% (z -0.39) | -0.10% (z -0.13) | -1.25% (z -1.25) |

### The verdict, by the registered rule

"Not worse" needs all four: (a) `protocol.verdict` on miss size adopts by some path (sound path: pooled and starters
z at or above -1); (b) `protocol.season_check` finds no season below z -2 (exactly one = passes only under the
adopt-and-guard rule of 25 Dec); (c) close calls pooled z at or above -1; (d) five-week sum pooled and starters z at
or above -1. Column (a) shows `protocol.verdict`'s season-weighted pooled figure, which is why "All three" reads
-0.14% there and -0.12% above.

| Position | (a) miss size: path | (b) seasons below z -2 | (c) close calls z | (d) sum z, pooled / starters | Result |
|---|---|---|---|---|---|
| All three | -0.14% z -1.62, starters z -1.34: no path | none | 2.01 | -6.86 / -2.86 | **FAIL** |
| RB | -0.55% z -2.45, starters z -2.32: no path | [2021] | -1.56 | -3.72 / -2.14 | **FAIL** |
| WR | +0.05% z 0.47, starters z 0.64: sound | none | 2.59 | -6.31 / -2.0 | **FAIL** |
| TE | +0.07% z 0.62, starters z 1.63: sound | none | 1.82 | -1.62 / -0.44 | **FAIL** |

- **RB: FAIL**, on all four checks. One clearly worse season (2021) would alone have meant "only with a season
  guard", but the pooled miss size, the starters and the sums fail too. *The same model costs 0.57% of the miss size
  here, 0.94% for starting RBs, and 1.57% on five-week sums.*
- **WR: FAIL**, on check (d) only. Miss size and close calls pass (sound path; six of six seasons won or tied
  on the rule's count). *The same model costs 2.06% on five-week sums here (starters 1.25%), and nothing on the
  shown weekly numbers.*
- **TE: FAIL**, on check (d) only, and narrowly: sums pooled z -1.62 against a bar of -1; starters' sums are fine
  (z -0.4). *The same model costs 0.45% on five-week sums here; the shown weekly numbers are level to slightly better.*
- Under the registration a failing position is not built on; each line in italics goes to the owner for his word.

### Why (the diagnostics; none can be adopted)

- **The line for a week nobody has posted yet is the main cost.** With the real closing lines (not knowable at build
  time, an upper bound only) the same design beats today's weekly number: +0.26% (z 3.0), starters +0.57%, close
  calls +1.02 points. Against the primary that is +0.39% (z 7.3); RB +0.91%. So the most a perfect line could add
  is 0.39%, and the estimated line the build makes today gives all of it away and more. Even with perfect lines the
  five-week sums stay worse at WR (-1.30%, z -4.3).
- **Each week's own game adds nothing over holding the level flat** (primary against `same_model_flat`): miss size
  -0.10% (z -1.6), close calls +0.19 points (z 1.1), sums -0.92% (z -5.2). Only TE gains from its own game (+0.20%,
  close calls +1.16 points, z 2.8).
- **The flat build fails too** (`same_model_flat`: this week's recipe and layers on today's next/neutral structure).
  Pooled it is level on miss size (-0.02%) but sums are 0.68% worse (z -4.7). RB fails everything (-0.31%, close
  calls -1.19 points, z -3.0). WR wins miss size (+0.19%, z 2.8) and close calls (+0.91 points, z 3.2) but fails the
  sums (-0.52%, z -2.8). TE fails miss size (-0.07%, z -2.3, two seasons below -2).
- **RB's this-week stack is not better a week or more ahead** (`recipe_only`): -0.12% at RB (z -1.1), close calls
  -0.69 points (z -1.9). WR and TE score exactly 0: their recipe is already the same one.
- **Holding this week's number flat** (`hold_this_week`): level on miss size (-0.04%), close calls +1.45 points
  (z 5.9), sums -0.38% (z -1.5); 2026 clearly worse (-0.75%, z -2.9).
- **RB family choice** (`rb_nested_family`, 2025 only, 3,852 rows): the stored family -0.86% against today's number,
  today's family -0.68% on the same rows. Using today's family in every season did not flatter the primary.
- **Where the sums are lost** (post hoc, descriptive, decides nothing): all of it in weeks +2 to +5 (-2.06%, z -7.8;
  week +1 alone is +0.35%). The own-game number runs higher on the mean basis than today's (WR +0.36 points a week
  over actual against +0.11; RB starters +0.21 against -0.01). Taking each side's level error out in sample leaves
  -0.83% (z -4.0), so about half is level and half is week-to-week error. With closing lines and the level taken out
  the sums are level (+0.03%). The WR rise appears with closing lines too, so it comes from the future row or the
  layers, not the line; it was not traced further.

### The held 30% lean on the shown numbers: keep it

The owner approved it for 2027 ("Apply to median too"). The question here was whether the same model would carry it,
so it could be dropped or folded in. **It does not. Keep the lean as approved.**

- The held lean on its own, on these rows: miss size **+0.27%** (z 6.2), better or level in all six seasons (2026
  +0.04%); close calls **+1.20 points** (z 7.0), better in every season; RB +0.32%, WR +0.34%; sums untouched (the
  mean basis already has it).
- The same model against it, same rows: miss size **-0.39%** (z -4.7), close calls **-0.74 points** (z -3.1); RB
  -0.90%, WR -0.27%. The flat build against it: -0.29% (z -5.6), close calls -0.93 points.
- This week's model has a 30% Base share inside it, but taking it also brings the estimated-line layers and the
  higher level, and those cost more than the share earns.

### Every variant, the numbers

Top six rows against today's number; the last four are paired comparisons of two variants (+ = the first is better).

| Variant | Miss size | Starters | Close calls | Five-week sum | RB miss / calls / sum | WR | TE |
|---|---|---|---|---|---|---|---|
| same_model_own_game | -0.12% (z -1.46) | -0.22% (z -1.34) | +0.46 pts (z 2.01) | -1.60% (z -6.86) | -0.57% (z -2.72) / -0.71 pts (z -1.56) / -1.57% (z -3.72) | +0.07% (z 0.7) / +0.82 pts (z 2.59) / -2.06% (z -6.31) | +0.13% (z 1.09) / +0.84 pts (z 1.82) / -0.45% (z -1.62) |
| same_model_flat | -0.02% (z -0.33) | -0.14% (z -1.66) | +0.27 pts (z 1.38) | -0.68% (z -4.72) | -0.31% (z -2.55) / -1.19 pts (z -2.98) / -1.19% (z -3.64) | +0.19% (z 2.81) / +0.91 pts (z 3.21) / -0.52% (z -2.77) | -0.07% (z -2.26) / -0.31 pts (z -1.34) / -0.19% (z -1.66) |
| recipe_only | -0.04% (z -1.14) | -0.10% (z -1.49) | -0.16 pts (z -1.86) | -0.04% (z -0.44) | -0.12% (z -1.14) / -0.69 pts (z -1.86) / -0.11% (z -0.44) | +0.00% (z 0.0) / +0.00 pts (z 0.0) / +0.00% (z 0.0) | +0.00% (z 0.0) / +0.00 pts (z 0.0) / +0.00% (z 0.0) |
| lean_only_held | +0.27% (z 6.24) | +0.15% (z 2.1) | +1.20 pts (z 6.99) | +0.00% (z 0.0) | +0.32% (z 4.29) / +1.15 pts (z 3.19) / +0.00% (z 0.0) | +0.34% (z 4.69) / +1.45 pts (z 6.56) / +0.00% (z 0.0) | +0.00% (z 0.0) / +0.00 pts (z 0.0) / +0.00% (z 0.0) |
| hold_this_week | -0.04% (z -0.35) | -0.22% (z -1.38) | +1.45 pts (z 5.93) | -0.38% (z -1.48) | -0.25% (z -1.46) / +0.87 pts (z 1.95) / -0.21% (z -0.5) | +0.04% (z 0.28) / +1.64 pts (z 5.8) / -0.73% (z -1.94) | +0.12% (z 0.8) / +1.58 pts (z 3.14) / +0.26% (z 0.52) |
| own_game_closing_lines | +0.26% (z 3.0) | +0.57% (z 3.22) | +1.02 pts (z 4.3) | -0.67% (z -2.86) | +0.35% (z 1.57) / +0.70 pts (z 1.53) / -0.03% (z -0.06) | +0.26% (z 2.54) / +1.16 pts (z 3.47) / -1.30% (z -4.26) | +0.15% (z 1.15) / +0.95 pts (z 1.85) / -0.12% (z -0.45) |
| primary_vs_flat | -0.10% (z -1.63) | -0.08% (z -0.57) | +0.19 pts (z 1.1) | -0.92% (z -5.22) | -0.26% (z -1.61) / +0.48 pts (z 1.2) / -0.37% (z -1.49) | -0.12% (z -1.75) / -0.09 pts (z -0.43) / -1.52% (z -5.54) | +0.20% (z 1.76) / +1.16 pts (z 2.75) / -0.25% (z -1.0) |
| primary_vs_lean_only_held | -0.39% (z -4.7) | -0.37% (z -2.22) | -0.74 pts (z -3.11) | -1.60% (z -6.86) | -0.90% (z -4.34) / -1.86 pts (z -3.66) / -1.57% (z -3.72) | -0.27% (z -2.69) / -0.63 pts (z -2.05) / -2.06% (z -6.31) | +0.13% (z 1.09) / +0.84 pts (z 1.82) / -0.45% (z -1.62) |
| flat_vs_lean_only_held | -0.29% (z -5.64) | -0.29% (z -3.27) | -0.93 pts (z -5.34) | -0.68% (z -4.72) | -0.64% (z -5.46) / -2.34 pts (z -6.16) / -1.19% (z -3.64) | -0.15% (z -2.06) / -0.53 pts (z -2.38) / -0.52% (z -2.77) | -0.07% (z -2.26) / -0.31 pts (z -1.34) / -0.19% (z -1.66) |
| closing_vs_primary | +0.39% (z 7.26) | +0.79% (z 6.09) | +0.56 pts (z 5.63) | +0.92% (z 7.28) | +0.91% (z 6.41) / +1.41 pts (z 6.43) / +1.51% (z 5.89) | +0.18% (z 4.28) / +0.34 pts (z 2.5) / +0.74% (z 5.05) | +0.02% (z 0.23) / +0.11 pts (z 0.34) / +0.33% (z 1.71) |

`qb_k_def_same`: not run (not built inside the budget; QB, K and DEF are covered by the inventory below only).

### What would change on the board

Not measured on a saved board: the only one here (`.cache/boards/11.json`) is from the end of the 2026 season, the
store has no rows for 2026 Weeks 16-17, and a new number needs the own-game pass, so it would have been a build, not
a lookup. The frame's distribution instead (shown number, points; "starters" = top 24 at the position):

| Position | Week | All: median / 90th pct change | Starters: median / 90th pct | Starters moved 0.5+ | Starters moved 2+ |
|---|---|---|---|---|---|
| RB | +1 | 0.36 / 1.07 | 0.54 / 1.47 (avg +0.33) | 53.1% | 3.5% |
| RB | +2, +3 | 0.54 / 1.71 | 0.88 / 2.51 (avg +0.37) | 68.9% | 16.6% |
| RB | +4, +5 | 0.55 / 1.72 | 0.94 / 2.53 (avg +0.37) | 70.8% | 16.9% |
| WR | +1 | 0.21 / 0.63 | 0.26 / 0.73 (avg +0.01) | 21.6% | 0.1% |
| WR | +2, +3 | 0.39 / 1.03 | 0.46 / 1.22 (avg +0.12) | 47.0% | 1.4% |
| WR | +4, +5 | 0.4 / 1.02 | 0.46 / 1.19 (avg +0.12) | 46.6% | 1.6% |
| TE | +1 | 0.0 / 0.1 | 0.0 / 0.15 (avg +0.01) | 1.6% | 0.0% |
| TE | +2, +3 | 0.24 / 0.71 | 0.32 / 0.95 (avg +0.16) | 32.5% | 0.1% |
| TE | +4, +5 | 0.23 / 0.73 | 0.32 / 0.98 (avg +0.17) | 33.3% | 0.2% |

- Five-week sums for starters (mean basis) would move by a median 2.15 points at RB (one in ten by 6.6 or more),
  1.24 at WR (4.18), 0.92 at TE (2.69), and on average upward: +0.81, +0.70, +0.49.
- 31% of close calls would flip (RB 36%, WR 30%, TE 26%; 27% among starters), which is why the ranking of adds and
  drops would visibly reshuffle even where the accuracy is level.
- The flat build moves much less: starters' later weeks by a median 0.46 (RB), 0.29 (WR), 0.00 (TE).

### Cost (not incurred: nothing passes)

Offline measurements from the frame run, not from the Actions runner.

| | Measured | In a live build |
|---|---|---|
| One future week's rows | 9 s of store columns uncontended; 19 s median under load with both line versions; one cold champion pass 31 s | 2 to 5 minutes more per full build mid-season (11 future weeks at Week 6), more in September |
| Memory | peak 5.0 GB with one season's facts loaded | weeks are made one at a time; no new peak expected, not tested on the runner |
| Team-news (fast) builds | – | none: they would re-score the full build's saved rows with today's statuses, as next week does now |
| Actions minutes | – | 19 regular builds a week, about 82 a month: +165 to +410 minutes a month against 350 of headroom (about 1,650 of 2,000 used). The top of that range does not fit. |
| The flat build | no new rows; one more scoring pass on rows the build already has | seconds |

### Limits

- The frame tree is own_model FIELDS_VERSION 19; main is 20. Both sides were scored on the same tree.
- RB uses today's family in all six seasons (not nested in time); the 2025 nested check above points the same way.
- The five-week sum is five weeks, not the rest of the season, and counts only weeks he played for the same team.
- Week +1 lines are the frame's (the schedule's, posted a week ahead); weeks +2 on use the build's own estimated line.
- Future rows carry no statuses, weather or ranks; "key teammate out" triggers cannot fire on them (Task 1's
  departures, below). The chance of playing is applied on top as today and was not scored.
- QB, K and DEF were not scored.
- 2026 has 7,020 rows (its Weeks 16-17 are not in the store yet).
- The "where the sums are lost" numbers and the week +1 cell are post hoc readings of a failed primary.

Numbers: `reports/future_same_model.json`. Script: `scripts/dev/futuremodel/score.py`.

Registration: `reports/registry/future_same_model.jsonl` (commit 8c1222af, before any score): one primary,
`same_model_own_game`, and seven diagnostics. Frame script: `scripts/dev/futuremodel/frame.py`.
Line numbers are this branch's (main at 799760a0).

## Inventory: what makes each number today

"Blend" = `scripts/blend_live.py` `healthy` (:238) on the weekly export (`scripts/train_blend.py` `recipes` :920).
"Base" = own_model through `matrix.live` (`scripts/matrix.py:1520`). L2 = linear, M1 = boosted trees, champ = the Base as
a member, R3m = the weekly-rank member, family = RB's context members (today L3, A4, H5, M1).

### RB, WR, TE

| Horizon | RB | WR | TE |
|---|---|---|---|
| **This week** (`RECIPE["this"]`, `blend_live.py:58`) | Stack of champ + family + rank member (R3+s) when the weekly scrape is at most 3 days old (`own_model.rank_fresh` :1985), else the same stack without it (E3+s). | Weighted L2, M1 and rank member (R3+s) when fresh, else the plain average of L2 and M1 (E4+s). | Average of champ, L2, M1 and the rank member (R3+s) whenever a scrape exists, else champ, L2, M1 (E6+s). |
| This week's layers (`blend_model.from_members` :1294) | Base share 0.30 + up to 0.10 by the line (`R1_DERIVED` :882); high-line lift at 25+ implied, capped 0.05 (:1162); triggered recency 0.10 (:1060); statuses, weather and inactives in the row. | Base share 0.30 + up to 0.10; QB-change lean to 0.5 (:931); return lean (:957) unless the rank member reads returns; triggered recency 0.10, 0.5 on a QB change; rain as an input (:113). | Line lean, 0 to 0.5 by the line (:847); QB-change lean; high-line lift; triggered recency 0.10; rain as an input. |
| **Next week** (`RECIPE["next"]` = "later"; rows `fs_live.next_week_rows` :445) | Average of champ, L2, M1 (E6+s). **Differs:** no family stack. | Average of L2, M1 (E4+s): the same recipe as this week without a rank. | Champ, L2, M1 (E6+s): the same recipe as this week without a rank. |
| Next week's layers | Line lean only (0 to 0.5), high-line lift. **Differs:** no Base share, no triggered recency, no rank, no statuses, no rain. | Line lean only. **Differs:** no Base share, no QB-change lean, no return lean, no triggered recency, no rank, no statuses, no rain. | Line lean, high-line lift. **Differs:** no QB-change lean, no triggered recency, no rank, no statuses, no rain. |
| **Each week after next** (`later_weeks.later_value` :238, `weekly` :256; `model.skill_ros_live` :912) | Shown number (median): 0.5 x next week + 0.5 x the Blend on a neutral game (recipe "later", no layer at all). Held flat to Week 17; byes empty. Sums (mean): the same, then 0.70 x it + 0.30 x the Base's own later value (`DERIVED_R1_FLAT` :115). **Differs:** recipe, every layer, and the week's own game is not read. | As RB (the 0.30 share applies on the mean). **Differs:** every layer; the week's own game is not read. | 0.5 x next week + 0.5 x neutral on both bases; no Base share. **Differs:** every layer; the week's own game is not read. |
| **Rest of season** (`model.Ctx.ros_live` :968) | Sum of the mean weeks above; then the absence rule (`waivers.priced_ros` :884) and the delivery factors 0.919 to 0.847 (`scripts/delivery.py`, `waivers.delivered` :862). | same | same |
| **Weeks 15-17** (`playoff_avg`, `model.py:855`) | The same weekly numbers, averaged; counted 1.5x in waivers. No model of its own. | same | same |
| **Trade values** (`trades.ros_weekly` :606) | `Ctx.ros_live` + `priced_ros`: the same weeks as the card, plus keeper value. | same | same |
| **Keeper, next season** (`keepers.project` :516, `prospect_project` :718) | A different question (next season's points a game over replacement): carryover from this season's points, games and age; young players the prospect model. Not a weekly model. | same, WR adds off-season context | same |

### QB, K, DEF (no Blend; `data/blend_switch.json` has no entry for them)

| Horizon | QB | K | DEF |
|---|---|---|---|
| This week | Base (`matrix.live`, mean + shift, `own_model.FIT_MODE` :284) with the QB component model. | Base with `own_model.add_k`. | Base with the defence inputs. |
| Next week | The same model on next week's game (`model.next_week_values` :1420). **Same model**; no statuses, no weather. | same | same |
| Each week after next | `model.qb_weekly` :1007: next week's number x how the component projection (`qb_proj`) rates that week's opponent and line against next week's, clipped 0.75 to 1.30 (`model.qb_ros` :1055). **Differs:** a scaled level, not the model run on that game. | `waivers.kdef_ros_live` :2809: the K/DEF week model (`scripts/kdef.py`) x the Base's view of him this week (`matrix.scale` :1675). **Differs:** a second, simpler model, scaled. | same as K |
| Rest of season, Weeks 15-17, trades | Sums of those weeks; QB and K take the delivery factors, DEF counts in full. | | |
| Keeper | QB as RB/WR/TE; K and DEF are never kept. | | |

### Why a future week differs from this week, case by case

| Difference | Reason | Where it was decided |
|---|---|---|
| No weekly rank after this week | Missing input: a rank for a later week does not exist. | CLAUDE.md "Expert ranks: one use only"; `reports/foundation_rankgate.md` |
| No statuses, inactives or weather after this week | Missing input: the report, the forecast and inactives are this week's. Rain was tested a week ahead and found to be noise. | `reports/research_rain_blend.md` section 5 (`blend_live.no_rain` :1079) |
| Lines after next week | Missing input: books post about a week ahead. The Base estimates a later line from each side's scoring (`model.Data.lines`, `model.py:226`). | `reports/research_later_weeks.md` |
| RB recipe E6+s instead of the stack | An adopted test: the plain average beat the stack a week and more ahead. | `reports/foundation_champion_check.md` ("Later weeks and rest of season: E6+s", +1.8%, z 8.5) |
| Next + neutral, held flat, instead of each week's game | An adopted test on the Base: its week-to-week moves on estimated lines made later weeks less accurate than a flat level. | `reports/research_later_weeks.md` (+0.91%, z 6.3); re-checked on the Blend, `reports/later_weeks_blend_recheck.md` |
| No Base share on next week; none on the shown later weeks; 0.30 on the sums at RB/WR only | The share was derived on this week's rows only (no point-in-time later rows were on disk); the sums got it on 24 Dec; the shown weeks are held. | `reports/redo_r1_blend_leans.md`, `reports/later_weeks_r1_flat.md` |
| No QB-change lean, triggered recency, return lean after this week | Never tested on a future row (`QB_LEAN_KINDS`, `TRIG_KINDS`, `blend_live.py:60-61`). | `reports/blendfix2_round.md`, `reports/research_wr_qb_lean.md` |
| QB later weeks scaled, K/DEF from a second model | Cost and an adopted test: a Base pass per later week costs about as much as this week's pass. | `reports/research_2026_11_30.md` (QB anchor: +0.94%, z 2.55) |
| Delivery factors, absence rule on later weeks | Not a model difference: they price missed games on top of whatever the weekly number is. They stay as they are under any outcome here. | `reports/research_delivery.md`, `reports/returns.md` |

## Design: "this week's model" on a future week

**The number.** For an RB, WR or TE and any week w after this one: `blend_live.healthy(model, rows_w, "this")`,
the function that makes this week's number, on a row built for week w's own game, with no rank scrape. No next/neutral
mixing and no extra Base share on top (this week's recipe already carries its own).

| | RB | WR | TE |
|---|---|---|---|
| Recipe served on a future row | E3+s (stack without the rank member) | E4+s | E6+s |
| Layers that can fire | Base share 0.30 to 0.40, high-line lift, triggered recency | Base share 0.30 to 0.40, QB-change lean, return lean, triggered recency | line lean, QB-change lean, high-line lift, triggered recency |
| What changes against today | recipe, the Base share on the shown weeks, each week's own game | the Base share on the shown weeks, the leans, each week's own game | the leans, each week's own game. Next week on its own is unchanged unless a QB change or a trigger fires. |

**Stand-ins for what a future week does not have** (fixed in the registration, none tuned):

| Missing | Stand-in | Why |
|---|---|---|
| Weekly rank | none: the model's own rank-free recipe | That is what the model serves today when a scrape is stale. |
| Lines, week +1 | the posted line | Books post a week ahead; the frame's next-week rows already use it. |
| Lines, week +2 on | `model.Data.lines` (`scripts/model.py:226`, `_ppg` :222): team spread = mean(own points scored, opponent's allowed) - mean(opponent's scored, own allowed), total = their sum, last 8 games; 0 and 44 with under 2 games | The estimate the live build already makes for a week with no line (`matrix.live` for a later week, `model.base_later_values` :1464). Never the closing line. |
| Moneyline, odds | none (the win-probability columns take the training fill) | No book has posted them. |
| Weather | none: rain empty, wind and cold flags 0 | A forecast a week out was tested as noise. |
| Statuses | none in the row; the chance of playing is applied on top by the absence rule as today | The report is this week's. |
| Opponent strength | as known now | Point in time. |
| His own history | as known now: the champion's columns from this week's row, re-set to that week's opponent, line and rest | Point in time. |

**What the live build would run.**
- Full build: for each week from next week to Week 17, `fs_live.live_rows` for that week on the facts already loaded
  (one load, about a minute and 3 GB, shared with this week's rows), with the estimated line written into that week's
  schedule record, then `blend_live.healthy(kind "this")` and the existing merge into the values. Next week's rows are
  made today already; the new work is weeks +2 to 17. Byes stay empty.
- Fast (team-news) build: reads the full build's saved copy, as it does for next week today. Future rows carry no
  statuses, so nothing in them changes with team news.
- The champion member needs the Base on that week's game: a `matrix.live` pass per week (the pass
  `model.base_later_values` already knows how to run and keep). This is the larger cost.
- Consumers do not change: `Ctx.ros_live`, `week_value.card_weeks`, Future lineups, waivers and trades read the
  same weekly dict; `later_weeks.weekly` would be bypassed for a position whose switch is on. The switch is per
  position; a position that fails stays on today's rule.

**Cost, first estimate (measured offline on this machine, not on the Actions runner).**

| Step | Measured | Per full build at Week 9 (8 future weeks) |
|---|---|---|
| Store columns for one future week (`live_rows` without the champion pass) | 6 to 9 s | about 1 min |
| Champion rows for one future week (`matrix.week_rows` through `fs_live.champion_rows`) | 31 s on a cold call (one measurement) | up to 4 min |
| Scoring three positions on one week's rows | under 1 s | seconds |
| Memory | peak 4.4 GB with one season's facts and a week's rows in hand | no new peak expected: weeks are made one at a time |

So a full build grows by roughly 2 to 5 minutes mid-season and more in September (15 future weeks at Week 2). With
19 regular builds a week that is the main risk to the Actions budget (about 1,650 of 2,000 minutes used). The cheap
alternative, if the own-game rows do not earn their cost, is the registered diagnostic `same_model_flat` (this
week's recipe and layers on today's next-week and neutral rows: no new rows, no extra pass).

**Not covered here.** QB, K and DEF (diagnostic `qb_k_def_same`): the inventory shows where they differ; no values
were built for them in this task.

## The frame as built (Task 1)

`scripts/dev/futuremodel/frame.py`, run on the v19 tree `.claude/worktrees/basecheap` (own_model FIELDS_VERSION 19;
main is 20, as registered). Output: `.cache/futuremodel/rows/fut_<season>_<w0>.json.gz` (78 files, 955 MB: week
+2..+5 rows on the estimated and the closing line) and `.cache/futuremodel/fm_<POS>_<season>.json` (18 files: every
variant's [median, mean] per player-origin). Nothing was compared with actual points.

### Feasibility checks

| Check | Result |
|---|---|
| (i) Today's RB family can be fitted in every season | **Pass.** `train_blend.picks("RB", 2026)` = L3, A4, H5, M1, all in `train_blend.FITTERS`; fitted at all 78 RB origins. The stored families of 2021-24 cannot be (L5, A3, H3 have no fitter); 2025's (L3, A4, H1, M1) can. |
| (ii) WR and TE: is this week's rank-free recipe the "later" recipe? | **Yes** (`train_blend.recipes` :920: WR both E4, TE both E6). In the values, `recipe_only` equals the control on all 12,424 WR and 6,938 TE next-week numbers and all 13,586 / 7,578 neutral numbers (0 differ by more than 1e-9), so it must score exactly 0 there. RB differs (E3 against E6). |
| (iii) Cost of a future row | **Pass, no short cut by re-gaming.** Every week +2..+5 row was built by `fs_live.live_rows` itself. One week's store columns: 6 s players + 3 s teams; the whole step (both line versions, three positions, written) a median 19 s with four processes on 4 CPUs. All 78 origins: 73 minutes of wall time in two processes. |

### Checks that passed

- **The control reproduces.** Today's next-week and neutral numbers re-made here equal the existing frame's
  (`.cache/blend_recheck/vals_*.json` in the v19 tree) on every one of the 29,160 shared player-origins: largest
  difference 0.0, on the median and the mean. This holds at RB with today's family in place of the old
  substitution: the "later" recipe never reads the family. The old numbers are copied into each entry (`old`).
- **The two short cuts in the row build change nothing** (checked once a season, week 8, +2): against the plain
  `live_rows` call with the champion's own rows, 0 of 1,664 to 1,740 store columns differ at any position in any of
  the six seasons; computing the player table once for both line versions, 0 differ. (First try: one column, the
  player's age, differed because the id rows lacked the kickoff time; fixed before the walk.)
- **The line units are right.** Rebuilt from the schedule's closing line at +1, the champion's implied, spread,
  total and log-implied match its own next-week rows exactly (largest difference 0.0, 78 origins); short rest
  matches the store's on every row.
- **The estimate never fell back to its default** (0 and 44): 0 of 8,162 team-weeks.

### Rows

Player-origins: RB 7,996, WR 13,586, TE 7,578 (origin weeks 3..15, six seasons).

| Has a primary number at | RB | WR | TE |
|---|---|---|---|
| +1 | 7,299 | 12,424 | 6,938 |
| +2 | 7,078 | 12,055 | 6,714 |
| +3 | 6,397 | 10,924 | 6,085 |
| +4 | 5,830 | 9,942 | 5,534 |
| +5 | 5,267 | 8,966 | 4,985 |
| lacking one, +1..+5 summed | 8,109 | 13,619 | 7,634 |

A player-origin lacks a number for a week when that week is past Week 17, is his bye, he has no row in the store
that week, or (2026) the week is not in the store yet (Weeks 16 and 17: 2026 has 975 / 1,733 / 978 numbers at +2
against about 1,230 / 2,050 / 1,130 in other seasons). At +1 the primary exists exactly where today's next-week
number does. Graded rows lost to it: 11 of 72,162 (all at week +1). The closing-line diagnostic has a number on exactly
the same rows. `rb_nested_family`: 2025 only (1,232 / 1,235 / 1,124 / 1,030 / 916); 2026's stored family is
today's, so the primary is its own nested run there; 2021-24 cannot be fitted. own_model's own numbers (for the
control's 0.30 share): 6,146 RB, 10,165 WR, 4,904 TE player-origins, those the earlier caches hold.

### What a future row can and cannot feed this week's layers

| Layer | On a future row |
|---|---|
| Recipe | Always the rank-free one: RB E3+s, WR E4+s, TE E6+s (every origin, every horizon). |
| Base share / line lean | RB and WR: on every row (0.30 to 0.40). TE: 48% of +1 rows, 41% of +2..+5 rows have a lean above 0. |
| High-line lift | Fires on 25% of RB rows at +1 and 22% at +2..+5; TE 24% and 20%. |
| QB-change lean | Its three inputs are never empty. The QB's quality change and "new starter" are week w0's values carried forward; "last passer ruled out" is computed for the future week. |
| Triggered recency | Fires on 16% of RB, 15% of WR and 13% of TE rows at +1; 15%, 13%, 11% at +2..+5. The "key teammate out" triggers cannot fire: their five inputs need a status report and are empty on every future row. The returner inputs are empty on about 60% of RB and WR rows and 45% of TE rows; the new-team ramp is empty at RB and TE (the store keeps it for WR only). |
| Other inputs | 43 or 44 of the export's columns are empty on a future row (the report, practice and news columns), as on next week's rows today. The two win-probability columns are empty on estimated-line rows (no moneyline). |

### Departures from the registration, said plainly

1. **Player rows for a future week** come from the store's own rows of that week, not from a champion pass on the
   full cache, and the champion's group is not computed (all 86 of its columns are then set from week w0's row).
   Shown above to give the same store columns. It also means no champion value from after w0 can enter a row.
2. **+1 rows, three kept columns.** The existing frame's next-week rows carry "new starter" (WR, TE) from a champion
   row made after week w0's game. For the primary these take the store's week-w0 value instead (the QB-change lean
   reads it). The control does not read them and is untouched.
3. **Weather at +1** is the existing frame's (the champion's wind and cold flags for that game), shared by control
   and primary; at +2 on wind and cold are 0 and rain is empty.
4. **Opponent strength for a team idle at w0** uses its value one or two weeks earlier (9% of rows), else 1.0.
5. **Only the target week's schedule record is added** to the facts cut at w0; rest days come from that record.
6. **Not built:** `qb_k_def_same` (reported as not run). `lean_only_held` and `hold_this_week` need no new pass:
   the values hold the old numbers, own_model's own numbers, and his own-row level (`L_this`, with the rank member
   where the row has a rank; `this0`, rank-free with layers).

### Cost seen offline (for the live estimate above)

Fitting plus scoring all variants: RB 47 minutes, WR 36, TE 14 of process time for 78 origins each (the fit
dominates; the live build does not fit). Row build: peak 5.0 GB with one season's facts loaded.

## Every registered variant (`protocol.registry_table`)

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| future_same_model | same_model_own_game | primary | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. PRIMARY same_model_own_game: for every h = 1..5 the number is this week's served recipe run on week w0+h's own game: blend_live.healthy(kind 'this') with no rank scrape (ranks do not exist for a future week, so the model takes the rank-free path it already has: RB E3+s, WR E4+s, TE the unranked this_week spec) and every serve-time layer this week's row gets (blend_model.R1_DERIVED's Base share 0.30 + line term at RB/WR, the line lean, the high-line lift, the QB-change lean and triggered recency as that code computes them from the future row), both bases, no later_weeks mixing and no extra Base share on top. THE ROW for week w0+h: store columns from fs_live.live_rows on the facts cut at w0 plus week w0+h's schedule (live_replay.next_facts generalised to h); the champion's legacy columns from week w0's row re-gamed to w0+h's opponent, home/away and rest (review.regame). STAND-INS, fixed now: lines h = 1 as the existing frame (the schedule's, posted a week ahead); h >= 2 the estimated line the live build already makes for a week after next (the one model.base_later_values / matrix.live reads for that week: each side's scoring as known at w0), never the closing line; weather none (no_rain); statuses none (the row carries no statuses; the chance of playing is applied on top by the absence rule exactly as today and is not scored, rows are games he played); ranks absent; opponent strength as known at w0. RB FAMILY: the this-week family today's export serves (train_blend.picks('RB', 2026)) is used in all six seasons, refitted walk-forward, because the stored 2021-24 families hold members no exporter fits; that is a choice of family not nested in time, said now; if today's family cannot be fitted either, stop and report. Nothing else is chosen or tuned on these rows. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DECISION RULE, fixed now. 'Not worse' = all of: (a) protocol.verdict on loss 1 by season, targeted rows = starters, sound path open, adopts by any path (2-SE, small win or sound: pooled and starters z >= -1); (b) protocol.season_check: no season clearly worse (z < -2); exactly ONE clearly worse season is reported as 'passes only under the owner's adopt-and-guard rule of 25 Dec (a season guard on that season)', two or more block; (c) pick-right pooled z >= -1; (d) the five-week sum on the mean basis pooled z >= -1 and starters z >= -1. Per position, the same four checks on its own rows: the switch is per position, and a position that fails is NOT built on; it is reported to the owner as 'the same model costs X here' for his word (he has ruled before that a principle may be modelled when level or slightly worse). A horizon cell below z -2 is flagged and the report says which diagnostic covers it. If the primary passes, it is built behind a switch, OFF. Only this variant can adopt; every variant below is reported, run or not (a variant not run says why). SOUND: the owner's rule of 25 Dec 2026, 'Future weeks should use the same model that is used for this week': one model for one quantity; every input of the future row is a real point-in-time number or a named stand-in the live build can make, and nothing is fitted on the scored rows | 2026-12-25T21:17:43 | weekly MAE -0.122% z -1.46 (n 72151); seasons: 2021 -0.32% z -1.62, 2022 -0.04% z -0.26, 2023 +0.04% z 0.23, 2024 -0.03% z -0.12, 2025 -0.13% z -0.6, 2026 -0.33% z -1.3; starters -0.223% z -1.34; pick-right +0.46 pts z 2.01 (222759 pairs); five-week sum -1.604% z -6.86, starters -1.105% z -2.86; loss-1 path none; the four checks: FAIL // per position: RB weekly -0.568% z -2.72, pick-right -0.71 z -1.56, sum -1.567% z -3.72 -> FAIL; WR weekly +0.070% z 0.7, pick-right +0.82 z 2.59, sum -2.055% z -6.31 -> FAIL; TE weekly +0.127% z 1.09, pick-right +0.84 z 1.82, sum -0.445% z -1.62 -> FAIL |
| future_same_model | same_model_flat | diagnostic | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DIAGNOSTIC, never adoptable: This week's recipe and layers (as the primary) but on today's structure, no new rows: h = 1 on next week's row; h >= 2 = 0.5 x that + 0.5 x the same recipe on the neutral row (R1 Base share, no line lean on a neutral game). Says whether each week's own game (estimated lines, opponent) adds anything over holding the level flat; the cheap build if own-game rows cost too much. Primary against it, paired. | 2026-12-25T21:17:43 | weekly MAE -0.016% z -0.33 (n 72151); seasons: 2021 -0.05% z -0.44, 2022 -0.03% z -0.23, 2023 +0.05% z 0.47, 2024 -0.08% z -0.7, 2025 +0.02% z 0.18, 2026 +0.00% z 0.02; starters -0.145% z -1.66; pick-right +0.27 pts z 1.38 (222759 pairs); five-week sum -0.682% z -4.72, starters -0.703% z -2.81; loss-1 path none; the four checks: FAIL (diagnostic, never adoptable) // primary against it: weekly -0.105% z -1.63, pick-right +0.19 z 1.1, sum -0.915% z -5.22 |
| future_same_model | recipe_only | diagnostic | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DIAGNOSTIC, never adoptable: Today's structure and today's layers, only the recipe changed to this_week's rank-free one (RB E3+s for E6+s; WR and TE unchanged, checked to score exactly 0 where the spec is the same). Isolates the RB stack a week and more ahead (reports/foundation_champion_check.md chose E6+s for RB later weeks). | 2026-12-25T21:17:43 | weekly MAE -0.038% z -1.14 (n 72151); seasons: 2021 -0.02% z -0.29, 2022 +0.03% z 0.37, 2023 -0.02% z -0.22, 2024 -0.08% z -0.97, 2025 -0.10% z -1.22, 2026 -0.05% z -0.61; starters -0.101% z -1.49; pick-right -0.16 pts z -1.86 (222759 pairs); five-week sum -0.035% z -0.44, starters -0.093% z -0.58; loss-1 path none; the four checks: FAIL (diagnostic, never adoptable) // WR/TE max abs difference from the control 0 (scores 0 there) |
| future_same_model | lean_only_held | diagnostic | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DIAGNOSTIC, never adoptable: The held extension exactly: today's recipe and structure, + the flat 0.30 Base share on the MEDIAN basis at RB/WR for h >= 2 (later_weeks.DERIVED_R1_FLAT with 'median' in R1_FLAT_BASES); h = 1 unmoved. Answers drop / keep / fold in: compared with the primary paired, on the same rows. | 2026-12-25T21:17:43 | weekly MAE +0.269% z 6.24 (n 72151); seasons: 2021 +0.22% z 1.78, 2022 +0.43% z 4.21, 2023 +0.36% z 3.47, 2024 +0.35% z 3.53, 2025 +0.12% z 1.33, 2026 +0.04% z 0.4; starters +0.148% z 2.1; pick-right +1.20 pts z 6.99 (222759 pairs); five-week sum +0.000% z 0.0, starters +0.000% z 0.0; loss-1 path small win; the four checks: PASS (diagnostic, never adoptable) // primary against it: weekly -0.392% z -4.7, pick-right -0.74 z -3.11, sum -1.604% z -6.86 |
| future_same_model | hold_this_week | diagnostic | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DIAGNOSTIC, never adoptable: This week's served number at the origin (recipe this_week on his own row, the rank member where the row has a rank) held flat for h = 1..5. A baseline: how much of any gain is just the level. | 2026-12-25T21:17:43 | weekly MAE -0.035% z -0.35 (n 72151); seasons: 2021 +0.10% z 0.4, 2022 +0.18% z 0.69, 2023 +0.28% z 1.23, 2024 -0.15% z -0.64, 2025 -0.17% z -0.71, 2026 -0.75% z -2.87; starters -0.223% z -1.38; pick-right +1.45 pts z 5.93 (222759 pairs); five-week sum -0.382% z -1.48, starters -0.413% z -0.84; loss-1 path none; the four checks: FAIL (diagnostic, never adoptable) |
| future_same_model | rb_nested_family | diagnostic | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DIAGNOSTIC, never adoptable: The primary at RB with train_blend.picks(RB, season), the stored nested family, on the seasons where every member can be fitted (2025-26 expected). Sensitivity to the family choice named in the primary. | 2026-12-25T21:17:43 | RB [2025] only (3852 rows; 2026's stored family is today's, 2021-24 cannot be fitted): weekly -0.862% z -1.73 against the control; the primary on the same rows -0.679% z -1.36; nested against the primary -0.182% z -2.29 |
| future_same_model | own_game_closing_lines | diagnostic | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DIAGNOSTIC, never adoptable: The primary with week w0+h's real closing lines for h >= 2. NOT point-in-time, never adoptable: an upper bound on what a better line stand-in could buy. | 2026-12-25T21:17:43 | weekly MAE +0.264% z 3.0 (n 72151); seasons: 2021 +0.01% z 0.07, 2022 +0.22% z 1.22, 2023 +0.18% z 0.98, 2024 +0.40% z 1.87, 2025 +0.53% z 2.3, 2026 +0.22% z 0.68; starters +0.569% z 3.22; pick-right +1.02 pts z 4.3 (222759 pairs); five-week sum -0.669% z -2.86, starters +0.755% z 1.77; loss-1 path small win; the four checks: FAIL (diagnostic, never adoptable) // against the primary (the most a perfect line could add): weekly +0.385% z 7.26; NOT point-in-time |
| future_same_model | qb_k_def_same | diagnostic | FRAME. Rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE, the Blend frame of reports/later_weeks_blend_recheck.md and later_weeks_base_cheap.md (v19 tree: the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; champion member = the export's own; mean = unshifted + champion mean - champion median, floored at 0). own_model FIELDS_VERSION is 19 in that tree and 20 on main: said before the run; both sides are scored on the same tree. Graded rows: week w0+h, h = 1..5 (to Week 17), that he played for the same team as at w0; actual = league-scoring points. Every variant is scored on the identical rows (a row without the primary's number is dropped for all and counted). CONTROL = what the board serves today; it scores exactly 0. h = 1: the Blend on next week's game, recipe 'later' (WR E4+s; RB and TE E6+s), the line lean, no R1 Base share, no rain. h >= 2, median basis: 0.5 x that + 0.5 x the Blend on a neutral game (recipe 'later'). h >= 2, mean basis: the same on the means, then at RB and WR (1 - 0.30) x it + 0.30 x own_model's own later value (later_weeks.DERIVED_R1_FLAT, ON for the mean basis only: today's served sums); TE no share. Next week missing (his bye) -> the level, as live. LOSSES. (1) Weekly MAE on the median basis, h = 1..5 pooled, paired with the control, SEs clustered by target team-game: the primary loss. (2) Pick-right on close pairs (scripts/pairwise.py): same origin, position and target week, control values within 10%, median basis. (3) Five-week sum on the mean basis (one row per player-origin: the sum of his graded weeks' points against the sum of the values; clustered by team-season): the stand-in for the rest-of-season sum, named as five weeks, not the season. Each is reported pooled, by season (2026 one of six), by position, by horizon (1, 2-3, 4-5), by week band, and for starters (top 24 at the position on the control at the origin). DIAGNOSTIC, never adoptable: QB, K and DEF: own_model's this-week model run on each future week's game against today's model.qb_ros / waivers.kdef_ros_live, on scripts/research_delivery.py's frame if it can be made inside the budget; otherwise reported as not run, with the inventory saying where they differ. Its own idea if it shows a gain; never adopted from here. | 2026-12-25T21:17:43 | {"not_run":"not built inside the budget (Task 1, departure 7): QB/K/DEF are covered by the inventory only; its own idea if wanted"} |

## Build recommendation

Read by Task 3.

| Position | Own-game (the primary) | Flat (a diagnostic) | Build? |
|---|---|---|---|
| RB | **FAIL** (miss size, starters, close calls, sums; 2021 clearly worse) | fails (miss size -0.31%, close calls -1.19 points, sums -1.19%) | **No** |
| WR | **FAIL** (sums -2.06%, z -6.3; starters z -2.0) | fails (sums -0.52%, z -2.8) | **No** |
| TE | **FAIL** (sums -0.45%, z -1.6; all else passes) | fails (miss size z -2.3, two seasons below -2) | **No** |

- **Build nothing from this idea.** No position passes the registered rule on own-game, and the flat design, which
  was a diagnostic and would in any case need the owner's word or its own registration, fails its own checks at
  every position. Today's later-week structure stays.
- **Keep the held 30% lean on the shown numbers at RB and WR** (already approved for 2027): +0.27% miss size, +1.20
  points on close calls on these rows, and the same model is 0.39% worse than it.
- **For the owner, as questions** (he asked for the same model; the measured answer is that it costs accuracy):
  1. *The same model costs, per position:* RB 0.57% of the miss size (starting RBs 0.94%) and 1.57% on five-week
     sums; WR nothing on the shown weekly numbers but 2.06% on five-week sums; TE nothing on the weekly numbers and
     0.45% on five-week sums. Does he want it anyway at any position on principle? TE is the only close one.
  2. *Next week only:* week +1 on this week's model reads better (+0.13% miss size, z 1.8; close calls +0.55
     points, z 2.0; WR +0.34%, z 3.7). That is one cell of a failed test, so it needs its own registered test
     before any build. Worth running?
  3. *The line for weeks nobody has posted:* a perfect line would be worth 0.39% to this design (RB 0.91%). A
     better estimate than "each side's last eight games" is its own idea; without it the own-game design cannot pass.
- Not incurred: 2 to 5 minutes more per full build (up to +410 Actions minutes a month against 350 of headroom).

## Not built (Task 3)

Task 3 was to build this week's model for future weeks behind a switch that starts OFF, but only at positions where the
registered primary (`same_model_own_game`) passed. **It passed nowhere, so nothing was built.** No switch was added (no
`later_weeks.SAME_MODEL` constant, no data file), and no script, test, CI list or board changed.

- **Why:** the registered four-check rule failed at every position (the verdict table above; registry result line,
  `reports/registry/future_same_model.jsonl`):
  - RB failed all four checks: miss size -0.57% (z -2.7), starters -0.94%, 2021 below z -2, close calls -0.71
    points, five-week sums -1.57%.
  - WR failed only on five-week sums: -2.06% (z -6.3), starters z -2.0. The weekly numbers are level to better.
  - TE failed only on five-week sums, narrowly: -0.45% (z -1.62 against a bar of -1). Everything else passes.
- **Diagnostics are never built on:** `same_model_flat` (the cheap build) is a diagnostic, and it fails its own checks
  at every position anyway.
- **What stays:** today's later-week structure. Week after next and later are (next week + neutral game) / 2. The
  30% Base lean stays on the mean basis at RB and WR (live: `later_weeks.R1_FLAT_BASES = ("mean",)`), and its
  median-basis extension, approved for 2027 and held for this project, is no longer blocked by it: it is not on yet
  and is its own build. On these rows the extension is +0.27% miss size (z 6.2) and +1.20 points on close calls; the
  same model is 0.39% worse than it.
- **Asked of the owner** (his request was "Future weeks should use the same model that is used for 'this week'"; the
  measured answer is that it costs accuracy):
  1. The same model costs, per position: RB 0.57% of miss size (starting RBs 0.94%) and 1.57% on five-week sums; WR
     nothing on the weekly numbers but 2.06% on five-week sums; TE nothing on the weekly numbers and 0.45% on
     five-week sums. Does he want it anyway at any position (TE is the closest)? If yes, that position gets built
     behind an OFF switch on his word, and the held 30% median lean comes off there, because the same model replaces
     it.
  2. Next week (+1) on this week's model read better: +0.13% miss size (z 1.8), close calls +0.55 points (z 2.0),
     WR +0.34% (z 3.7). That is one cell of a failed test, so it needs its own registered test before any build. Run
     one?
  3. A better line estimate for weeks with no posted line is its own idea. A perfect line would be worth 0.39% to
     this design (RB 0.91%).

## Review (project manager, 25 Dec 2026)

- `score.py run --no-record` re-run from the stored frame: `reports/future_same_model.json` reproduced byte for byte
  (10 s); the registry's 8 registration lines are unchanged since commit 8c1222af and each has one result line.
- The branch changes only `reports/future_same_model.*`, the registry file and `scripts/dev/futuremodel/`; no live
  script, switch, data file or test changed, and no switch exists.
- With numpy hidden: `tests.test_protocol`, `test_later_weeks`, `test_future`, `test_blend_live` pass (183 tests).
- Not checked by the review: the 73-minute frame build itself (Task 1's equality checks were read, not re-run), and
  the build-time estimate, which is offline and not from the Actions runner.
