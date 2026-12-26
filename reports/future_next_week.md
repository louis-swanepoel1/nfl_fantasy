# Next week on this week's model, and a better line estimate

Owner, 26 Dec 2026: "Today's method + lean + 2 tests". Two follow-up tests of `reports/future_same_model.md`, both
registered before any score (`reports/registry/future_next_week.jsonl`, commit dc8b817d).

## Result

**(A) Next week on this week's model: WR passes, TE passes but changes nothing you would see, RB fails. WR and TE
are wired behind a switch that is OFF (`data/next_week_switch.json`); RB is not.** Only next week's number would
change; weeks after next keep today's method.

| Position | Miss size, next week | Close calls right | Five-week sum | Rule | Built |
|---|---|---|---|---|---|
| **WR** | **0.34% smaller** (z 3.7) | **+0.99 points** (z 2.5) | **+0.22%** (z 4.3) | PASS, small-win path | wired, off |
| TE | +0.01% (z 0.2) | +0.26 points (z 0.8) | -0.01% (z -0.6) | PASS, sound path (level) | wired, off |
| RB (version 20) | -0.11% (z -0.6) | -0.36 points (z -0.6) | -0.03% (z -0.3) | **FAIL**: starting RBs -0.40% (z -1.2), their close calls -1.79 points (z -2.1), their sums z -1.3 | not built |
| All three | +0.14% (z 1.8) | +0.59 points (z 2.2) | +0.10% (z 2.5) | PASS on the 2-SE line; wiring follows the positions | |

- **WR season by season** (miss size): 2021 +0.39%, 2022 +0.44%, 2023 +0.44%, 2024 +0.12%, 2025 +0.22%, 2026
  +0.51%: better in all six, close calls and sums better in all six too. Starting WRs +0.32% (z 1.8). Expected
  realised gain about +0.05% of next week's miss size (small win × 0.15). 17% of WR next-week numbers move by half
  a point or more: the QB-change lean and triggered recency, which today only run on this week's row.
- **TE** season by season: +0.12, -0.08, -0.03, -0.01, +0.14, -0.16%; no season below z -1.1 on miss size. Only 1%
  of TE next-week numbers move by half a point, because this week's rank-free TE recipe is already next week's.
- **RB** season by season: -0.30, -0.32, -0.24, -0.23, +0.12, +0.53%; no season below z -2, but the sound path is
  closed by the starters. RB keeps today's next-week number. On version 19 it reads the same (-0.13%, close calls
  -0.54 points: FAIL).
- The no-change control scores exactly 0; weeks +2 to +5 of the candidate equal the control's to the last digit.
  Six seasons count equally; 2026 is one of them.

**(B) A better line estimate for weeks nobody has posted: not answered.** The Test B worker returned nothing, so
there is no line-error table, no nested pick and no verdict; nothing is proposed for the readers of
`Data.lines` (QB, K, DEF and trades read it today; RB/WR/TE later weeks read a neutral game). Partial, untracked
scripts are in the worktree (`scripts/dev/futurenext/lines.py`, `frame_b.py`), not committed and not reviewed.

**WR five-week sums, in two lines.** This week's model on a future week's own game runs about 0.34 points a week
high at WR, and it is the future row's weather, not the recipe: every week +2 to +5 row carries wind 0, which the
model reads as a dome (+0.52 over a neutral game, against +0.12 for a real game). Not isolated exactly; the
confirming re-score with neutral or climate wind was not run.

**Version.** `own_model.FIELDS_VERSION` is 20 on main; `claude/wr-carryover-share` has not merged (not 21). WR
and TE stand on the stored values (version 20 changed RB only; checked column by column). RB was re-made on
version 20 at all 78 origins, so its FAIL counts. **When the WR carry-over merges (version 21), the WR result
must be re-run before the switch goes on.**

**What the wiring does when switched on** (`scripts/blend_live.py`, `load_next_switch`, `_next_this_guard`):
for WR or TE (`NEXT_POSITIONS`; RB set true in the file changes nothing), where the Blend serves the position, next week's value is finished with this week's recipe and layers on next
week's own row, without ranks (the same numbers as `blend_live.healthy` kind "this" on that row, which is what
the test scored). Today's next-week number stays in the entry (`later_healthy`, `later_mean`), and
`Ctx.skill_ros_live` builds the weeks after next from it (`model.later_next_value`), so the later-week average is
unchanged; the teammate-in-doubt mix moves both alike. If any player's new number can't be made, or the new
numbers leave the export's this-week output band, the position keeps today's next-week numbers and the page says
"WR next-week numbers use the later-weeks method this build: ...". Fast (team-news) builds re-finish the full
build's saved next-week members with today's champion, as they do now, so no stale number is served as the new
one. The ledger records `next_week_recipe` (e.g. {"WR": "this_week"}) while it serves; published boards strip it.
Off, missing or unreadable file: the board is byte-identical (unit tests; one local owner board build before and
after the change: identical, though in that snapshot the Blend itself fell back, "copy_changed", so the build
check covers the board path and the unit tests cover the Blend's next-week path).

**Switch-on cost.** Seconds: one more arithmetic finishing pass and one guard pass over next-week WR entries the
build already holds (no new rows, no new facts load, no new fit): well under a second a build, full or fast.
Actions minutes: about 0. The weekly training job, the exports and the Blend store need no change (the export
already carries the this-week recipe). The page changes only next week's WR numbers: Future lineups' next-week
tab, Start/Sit's next week, and the first week of every rest-of-season sum (values, drop costs, bids, trades
move only through that one week). Monitoring: four graded weeks after switch-on, which at Week 16 of 2026 means
next season; the ledger's `next_week_recipe` marks which builds served it.

**What was not run.** Test B entirely (all six registered variants: not run, worker returned nothing).
`plus1_estimated_line` (no +1 rows on the build's estimated line; about 97 minutes of refits). The WR wind
confirming run.

### Owner question

1. **Next week's WR number from this week's model?** Measured on 7,943 WR next-week games (2021-26): misses 0.34%
   smaller (z 3.7), close calls right 0.99 points more often (z 2.5), five-week sums 0.22% more accurate (z 4.3),
   better in all six seasons; expected realised gain about +0.05%. TE is level (wired, no reason to switch on);
   RB fails and is not built. The WR carry-over you approved will change WR's inputs. **Recommended: re-run this
   test once the WR carry-over merges, and switch WR on if it still passes** (alternative: switch WR on now and
   re-check after the merge).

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

## Registry (`protocol.registry_table`)

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| next_week_only | this_week_recipe_at_plus1 | primary | FRAME. The frame of idea future_same_model (reports/future_same_model.md, scripts/dev/futuremodel/frame.py and score.py): rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE; the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; graded rows are week w0+h (h = 1..5, to Week 17) that he played for the same team as at w0; actual = league-scoring points; every variant on identical rows; clusters are games (team-seasons for sums); six seasons weighted equally, 2026 one season among them. VERSION. own_model FIELDS_VERSION is 20 on main (claude/wr-carryover-share, which would make it 21 at WR, has NOT merged on 26 Dec 2026). The stored frame values are version 19; version 20 changed RB fields only (the share split by games at RB: vol, share, carry_share), so WR and TE are scored on the stored values and RB must be re-made on a version-20 tree before its verdict counts; an RB number from the version-19 values is reported as provisional and cannot adopt. RB uses today's Blend family in every season, as that frame did (stated, not nested); the stored 2025 family is a diagnostic. CONTROL (scores exactly 0): what the board serves today for every week: score.py's `control` (week +1 = the Blend's next-week value, recipe `later`; weeks +2..+5 = today's later-week method with the 0.30 Base share on the mean basis at RB and WR). CANDIDATE (the primary): week +1 ONLY is replaced by this week's served recipe on next week's own game, no ranks (the frame's P[1]: blend_live.healthy kind `this` on the next-week row); weeks +2..+5 are the control's, unchanged. LOSSES, all reported, in this order: (1) week +1 weekly MAE of the served number (median basis), paired, clustered by team-game; (2) pick-right on close pairs at week +1 (scripts/pairwise.py: same origin, position and target week, control values within 10%, median basis); (3) the five-week sum on the mean basis with only week +1 changed (one row per player-origin, clustered by team-season) and that single week's mean-basis MAE. Each pooled, season by season (2021..2026), by position, by build-week band (3-6, 7-12, 13-15) and for starters (top 24 at the position on the control at the origin). RULE, decided per position (RB, WR, TE) and for all three together; a position passes only with all four: (a) protocol.verdict on loss 1 (per-season paired gains, subset = starters, the sound statement below, protocol.py's defaults as they stand today: 2-SE and small-win need two thirds of seasons won or tied, sound path pooled and starters z >= -1) adopts by some path; (b) protocol.season_check / season_blocks as protocol.py has them today: a season blocks only below z -2, 2026 like any other; (c) close pairs pooled z >= -1; (d) the five-week sum pooled and starters z >= -1. The path that adopts and the expected realised gain are reported. A position that passes may be wired behind an OFF switch (no switch is turned on by this test); a position that fails keeps today's method. The all-three result is reported but the wiring follows the per-position results. Nothing is tuned on the scored rows: no constant is chosen here. SOUND: the owner's rule of 25 Dec 2026, 'Future weeks should use the same model that is used for this week', applied to the one future week whose game and posted line are real. | 2026-12-26T06:21:31 | {"by_position":{"RB":{"bars":{"a":false,"a_path":null,"a_verdict_adopts":false,"b":true,"b_seasons_below_minus2":[],"c":true,"c_close_pairs_z":-0.61,"d":false,"d_sum_pooled_z":-0.29,"d_sum_starters_z":-1.27,"expected_realised_pct":-0.009,"pooled_pct":-0.06,"pooled_z":-0.31,"result":"FAIL","starters_z":-1.21,"version":20},"plus1":{"close_pts":-0.364,"close_z":-0.61,"mae_pct":-0.114,"mae_z":-0.6,"path":null,"result":"FAIL","rows":4866,"starters_z":-1.21,"sum_pct":-0.026,"sum_z":-0.29},"seasons_close":{"2021":[0.176,0.15],"2022":[0.211,0.11],"2023":[-1.401,-1.03],"2024":[-0.786,-0.76],"2025":[0.231,0.19],"2026":[-0.835,-0.33]},"seasons_mae":{"2021":[-0.305,-0.83],"2022":[-0.318,-0.67],"2023":[-0.241,-0.5],"2024":[-0.225,-0.48],"2025":[0.121,0.25],"2026":[0.532,1.08]},"seasons_sum":{"2021":[-0.071,-0.46],"2022":[0.026,0.11],"2023":[0.029,0.14],"2024":[0.068,0.31],"2025":[-0.171,-0.67],"2026":[-0.037,-0.17]},"verdict":{"adopt":false,"expected_realised_pct":-0.009,"path":null,"pooled_pct":-0.06,"pooled_z":-0.31,"realised_factor":0.15,"reasons":["worse on the rows it targets (z -1.21, n 1407)"],"registry":null,"seasons_needed":4,"small_win":["pooled gain not above 2 SE (z -0.31)"],"starters_z":-1.21,"two_se":["pooled gain not above 2 SE (z -0.31)","pooled gain under 0.5% of the error (-0.06%)"],"watch":false,"wins_or_ties":6}},"TE":{"bars":{"a":true,"a_path":"sound","a_verdict_adopts":true,"b":true,"b_seasons_below_minus2":[],"c":true,"c_close_pairs_z":0.79,"d":true,"d_sum_pooled_z":-0.61,"d_sum_starters_z":-0.78,"expected_realised_pct":-0.0,"pooled_pct":-0.0,"pooled_z":-0.07,"result":"PASS","starters_z":0.3,"version":"19 = 20 (no WR/TE field changed)"},"plus1":{"close_pts":0.261,"close_z":0.79,"mae_pct":0.009,"mae_z":0.19,"path":"sound","result":"PASS","rows":3684,"starters_z":0.3,"sum_pct":-0.015,"sum_z":-0.61},"seasons_close":{"2021":[0.409,0.55],"2022":[-1.312,-2.36],"2023":[0.526,0.6],"2024":[0.433,0.46],"2025":[0.361,0.53],"2026":[1.821,1.59]},"seasons_mae":{"2021":[0.124,1.38],"2022":[-0.084,-0.89],"2023":[-0.031,-0.3],"2024":[-0.015,-0.1],"2025":[0.143,1.29],"2026":[-0.163,-1.09]},"seasons_sum":{"2021":[0.034,0.84],"2022":[-0.036,-0.73],"2023":[0.014,0.24],"2024":[-0.11,-1.39],"2025":[0.064,1.02],"2026":[-0.107,-1.73]},"verdict":{"adopt":true,"expected_realised_pct":-0.0,"path":"sound","pooled_pct":-0.0,"pooled_z":-0.07,"realised_factor":0.16,"reasons":[],"registry":null,"seasons_needed":4,"small_win":["pooled gain not above 2 SE (z -0.07)"],"starters_z":0.3,"two_se":["pooled gain not above 2 SE (z -0.07)","pooled gain under 0.5% of the error (-0.0%)"],"watch":false,"wins_or_ties":5}},"WR":{"bars":{"a":true,"a_path":"small win","a_verdict_adopts":true,"b":true,"b_seasons_below_minus2":[],"c":true,"c_close_pairs_z":2.51,"d":true,"d_sum_pooled_z":4.32,"d_sum_starters_z":3.23,"expected_realised_pct":0.052,"pooled_pct":0.35,"pooled_z":3.76,"result":"PASS","starters_z":1.82,"version":"19 = 20 (no WR/TE field changed)"},"plus1":{"close_pts":0.994,"close_z":2.51,"mae_pct":0.344,"mae_z":3.67,"path":"small win","result":"PASS","rows":7943,"starters_z":1.82,"sum_pct":0.216,"sum_z":4.32},"seasons_close":{"2021":[1.886,1.97],"2022":[2.263,2.31],"2023":[0.886,0.77],"2024":[0.26,0.35],"2025":[0.168,0.2],"2026":[0.501,0.39]},"seasons_mae":{"2021":[0.393,1.46],"2022":[0.444,2.18],"2023":[0.443,2.3],"2024":[0.115,0.55],"2025":[0.222,0.97],"2026":[0.514,1.91]},"seasons_sum":{"2021":[0.137,1.02],"2022":[0.036,0.35],"2023":[0.325,2.8],"2024":[0.183,1.65],"2025":[0.306,2.5],"2026":[0.385,2.47]},"verdict":{"adopt":true,"expected_realised_pct":0.052,"path":"small win","pooled_pct":0.35,"pooled_z":3.76,"realised_factor":0.15,"reasons":[],"registry":null,"seasons_needed":4,"small_win":[],"starters_z":1.82,"two_se":["pooled gain under 0.5% of the error (0.35%)"],"watch":false,"wins_or_ties":6}},"all":{"bars":{"a":true,"a_path":"small win","a_verdict_adopts":true,"b":true,"b_seasons_below_minus2":[],"c":true,"c_close_pairs_z":2.18,"d":true,"d_sum_pooled_z":2.46,"d_sum_starters_z":0.18,"expected_realised_pct":0.022,"pooled_pct":0.15,"pooled_z":2.02,"result":"PASS","starters_z":-0.15,"version":20},"plus1":{"close_pts":0.586,"close_z":2.18,"mae_pct":0.137,"mae_z":1.81,"path":"small win","result":"PASS","rows":16493,"starters_z":-0.15,"sum_pct":0.095,"sum_z":2.46},"seasons_close":{"2021":[1.297,1.76],"2022":[1.277,2.5],"2023":[0.309,0.44],"2024":[0.021,0.04],"2025":[0.208,0.38],"2026":[0.376,0.35]},"seasons_mae":{"2021":[0.122,0.7],"2022":[0.097,0.58],"2023":[0.154,0.85],"2024":[-0.015,-0.09],"2025":[0.174,0.88],"2026":[0.393,1.8]},"seasons_sum":{"2021":[0.048,0.54],"2022":[0.02,0.22],"2023":[0.18,2.12],"2024":[0.092,0.94],"2025":[0.11,1.07],"2026":[0.152,1.62]},"verdict":{"adopt":true,"expected_realised_pct":0.022,"path":"small win","pooled_pct":0.15,"pooled_z":2.02,"realised_factor":0.15,"reasons":[],"registry":null,"seasons_needed":4,"small_win":[],"starters_z":-0.15,"two_se":["pooled gain under 0.5% of the error (0.15%)"],"watch":false,"wins_or_ties":6}}},"rb_version":20,"report":"reports/future_next_week.md"} |
| next_week_only | plus1_on_lean_base | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): the same week +1 swap scored against, and summed with, the held median lean for weeks +2..+5 (score.py's lean_held: the owner's approved 30% Base lean on the median basis too), to show the week +1 result does not depend on which later-week method is live. | 2026-12-26T06:21:31 | {"by_position":{"RB":{"close_pts":-0.364,"close_z":-0.61,"five_week_sum_median_on_lean_base":{"gain":0.0057,"mae":12.2278,"n":6146,"pct":0.047,"z":0.51},"five_week_sum_median_on_todays_base":{"gain":0.021,"mae":12.3519,"n":6146,"pct":0.17,"z":1.9},"mae_pct":-0.114,"mae_z":-0.6,"path":null,"result":null,"rows":4866,"starters_z":-1.21,"sum_pct":-0.026,"sum_z":-0.29},"TE":{"close_pts":0.261,"close_z":0.79,"five_week_sum_median_on_lean_base":{"gain":-0.0002,"mae":8.8739,"n":4904,"pct":-0.002,"z":-0.1},"five_week_sum_median_on_todays_base":{"gain":-0.0002,"mae":8.8739,"n":4904,"pct":-0.002,"z":-0.1},"mae_pct":0.009,"mae_z":0.19,"path":null,"result":null,"rows":3684,"starters_z":0.3,"sum_pct":-0.015,"sum_z":-0.61},"WR":{"close_pts":0.994,"close_z":2.51,"five_week_sum_median_on_lean_base":{"gain":0.0143,"mae":11.0173,"n":10165,"pct":0.13,"z":2.76},"five_week_sum_median_on_todays_base":{"gain":0.0238,"mae":11.1578,"n":10165,"pct":0.213,"z":4.48},"mae_pct":0.344,"mae_z":3.67,"path":null,"result":null,"rows":7943,"starters_z":1.82,"sum_pct":0.216,"sum_z":4.32},"all":{"close_pts":0.586,"close_z":2.18,"five_week_sum_median_on_lean_base":{"gain":0.0085,"mae":10.8725,"n":21215,"pct":0.078,"z":2.18},"five_week_sum_median_on_todays_base":{"gain":0.0174,"mae":10.9758,"n":21215,"pct":0.159,"z":4.45},"mae_pct":0.137,"mae_z":1.81,"path":null,"result":null,"rows":16493,"starters_z":-0.15,"sum_pct":0.095,"sum_z":2.46}},"max_abs_diff_of_week_plus1_numbers":0.0,"note":"at week +1 the held lean and today's control are the same number, and the lean never touches the mean basis, so the three registered losses are identical by construction; the median-basis five-week sum is the one number that reads the base"} |
| next_week_only | plus1_recipe_only | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): week +1 with this week's rank-free recipe but today's layers (the frame's RO['N']): which part of the candidate carries the result (RB only differs; WR and TE score 0). | 2026-12-26T06:21:31 | {"v19_RB":{"close_pts":-0.199,"close_z":-0.36,"mae_pct":-0.028,"mae_z":-0.17,"path":null,"result":null,"rows":4866,"starters_z":-0.71,"sum_pct":0.017,"sum_z":0.22},"v20":{"RB":{"close_pts":-0.269,"close_z":-0.44,"mae_pct":-0.023,"mae_z":-0.13,"path":null,"result":null,"rows":4866,"starters_z":-0.76,"sum_pct":0.021,"sum_z":0.26},"TE":{"close_pts":0.0,"close_z":0.0,"mae_pct":0,"mae_z":0.0,"path":null,"result":null,"rows":3684,"starters_z":0.0,"sum_pct":0,"sum_z":0.0},"WR":{"close_pts":0.0,"close_z":0.0,"mae_pct":0,"mae_z":0.0,"path":null,"result":null,"rows":7943,"starters_z":0.0,"sum_pct":0,"sum_z":0.0},"all":{"close_pts":-0.063,"close_z":-0.44,"mae_pct":-0.007,"mae_z":-0.13,"path":null,"result":null,"rows":16493,"starters_z":-0.76,"sum_pct":0.007,"sum_z":0.26}},"wr_te_max_abs_diff":[0.0,0.0]} |
| next_week_only | plus1_rb_nested_family | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): RB 2025 only: the candidate with the stored (nested) RB family (the frame's PN[1]) against today's family on the same rows. | 2026-12-26T06:21:31 | {"v19":{"nested_family_vs_today":{"close_pts":-0.511,"close_z":-0.37,"mae_pct":-0.003,"mae_z":-0.01,"path":null,"result":null,"rows":876,"starters_z":0.45,"sum_pct":-0.198,"sum_z":-0.69},"nested_vs_todays_family":{"close_pts":-0.557,"close_z":-0.84,"mae_pct":-0.127,"mae_z":-1.32,"path":null,"result":null,"rows":876,"starters_z":0.52,"sum_pct":-0.013,"sum_z":-0.24},"rows_plus1":876,"seasons":[2025],"todays_family_same_rows":{"close_pts":0.046,"close_z":0.04,"mae_pct":0.124,"mae_z":0.26,"path":null,"result":null,"rows":876,"starters_z":0.36,"sum_pct":-0.185,"sum_z":-0.64}},"v20":{"nested_family_vs_today":{"close_pts":-0.416,"close_z":-0.32,"mae_pct":-0.023,"mae_z":-0.05,"path":null,"result":null,"rows":876,"starters_z":0.38,"sum_pct":-0.198,"sum_z":-0.68},"nested_vs_todays_family":{"close_pts":-0.648,"close_z":-0.99,"mae_pct":-0.144,"mae_z":-1.39,"path":null,"result":null,"rows":876,"starters_z":0.38,"sum_pct":-0.004,"sum_z":-0.06},"rows_plus1":876,"seasons":[2025],"todays_family_same_rows":{"close_pts":0.231,"close_z":0.19,"mae_pct":0.121,"mae_z":0.25,"path":null,"result":null,"rows":876,"starters_z":0.31,"sum_pct":-0.195,"sum_z":-0.66}}} |
| next_week_only | plus1_estimated_line | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): week +1 with the build's own estimated line in place of the schedule's posted line (how much of the gain needs next week's line to be posted at build time). May be reported as not run if the week +1 estimated-line rows do not fit the budget. | 2026-12-26T06:21:31 | {"not_run":"not run: week +1 rows on the build's estimated line were never made (the frame's estimated-line rows start at week +2), and no per-origin export is stored, so it needs the +1 rows re-gamed on model.Data.lines for 78 origins plus a refit of all 234 position-origins (about 97 minutes of process time in the frame's log, RB 47 + WR 36 + TE 14); outside this task's budget"} |
| next_week_only | plus1_rb_v19 | diagnostic | DIAGNOSTIC, never adoptable (frame, control and losses as the primary's): RB on the stored version-19 values, reported beside the version-20 result (provisional if version 20 could not be made). | 2026-12-26T06:21:31 | {"RB":{"close_pts":-0.541,"close_z":-1.01,"mae_pct":-0.128,"mae_z":-0.69,"path":null,"result":"FAIL","rows":4866,"starters_z":-1.03,"sum_pct":-0.032,"sum_z":-0.37},"all_three_with_v19_rb":{"close_pts":0.546,"close_z":2.02,"mae_pct":0.133,"mae_z":1.78,"path":"sound","result":"PASS","rows":16493,"starters_z":0.02,"sum_pct":0.093,"sum_z":2.45},"bars_on_v19_values":{"a":false,"a_path":null,"a_verdict_adopts":false,"b":true,"b_seasons_below_minus2":[],"c":false,"c_close_pairs_z":-1.01,"d":false,"d_sum_pooled_z":-0.37,"d_sum_starters_z":-1.1,"result":"FAIL"},"beside_v20":{"close_pts":-0.364,"close_z":-0.61,"mae_pct":-0.114,"mae_z":-0.6,"path":null,"result":"FAIL","rows":4866,"starters_z":-1.21,"sum_pct":-0.026,"sum_z":-0.29}} |
| line_estimate | nested_pick_into_own_game | primary | FRAME. The frame of idea future_same_model (reports/future_same_model.md, scripts/dev/futuremodel/frame.py and score.py): rolling origin 2021-26, build weeks w0 = 3..15, RB/WR/TE; the Blend export refitted as of every (season, w0) by train_blend.fit and scored through blend_live.healthy, the live function; graded rows are week w0+h (h = 1..5, to Week 17) that he played for the same team as at w0; actual = league-scoring points; every variant on identical rows; clusters are games (team-seasons for sums); six seasons weighted equally, 2026 one season among them. VERSION. own_model FIELDS_VERSION is 20 on main (claude/wr-carryover-share, which would make it 21 at WR, has NOT merged on 26 Dec 2026). The stored frame values are version 19; version 20 changed RB fields only (the share split by games at RB: vol, share, carry_share), so WR and TE are scored on the stored values and RB must be re-made on a version-20 tree before its verdict counts; an RB number from the version-19 values is reported as provisional and cannot adopt. RB uses today's Blend family in every season, as that frame did (stated, not nested); the stored 2025 family is a diagnostic. CANDIDATE LINE ESTIMATES for a game in week w0+h (h = 2..5) with no posted line, each made only from facts before week w0's kickoff: E0 today's (model.Data.lines: each side's points scored and allowed, last 8 games, this season; the control). R_pts: a ridge offence/defence rating per team from game scores (this season's games before w0, last season's rating carried in as a prior with a fitted carry weight, a fitted home edge). R_mkt: the same rating solved from the POSTED lines of weeks before w0 (team implied points = total/2 -/+ spread/2). R_mix: the average of R_pts and R_mkt. Each R with a pull toward the league mean that grows with weeks ahead (shrink s^h, s on a grid of at least 7 points, extended until the curve turns). Look-ahead lines posted by sportsbooks are a candidate ONLY if a dated, point-in-time history exists in nflverse schedules; nflverse's spread_line/total_line are the closing line with no post time, so unless the worker finds dated look-aheads this candidate is reported as not available, never back-filled from closing lines. LINE ERROR, scored first and reported for every candidate and grid point: MAE of the team's implied points, spread and total against the closing line later posted, by h and by season, seasons 2016-26. NESTED PICK: for scored season Y the candidate, ridge penalty, carry weight and shrink are the ones with the lowest implied-points line MAE on seasons before Y only (2016..Y-1); the fantasy-point rows of season Y never choose anything. CONTROL (scores exactly 0): the same-model own-game values for weeks +2..+5 on today's estimated line E0 (the frame's P[h], h >= 2). CANDIDATE (the primary): the same values re-made with the nested-picked line estimate in E0's place (the frame's rows step with the new line, everything else identical). This isolates what a better line is worth to a method that reads lines. LOSSES: (1) weekly MAE weeks +2..+5, served (median) basis; (2) pick-right on close pairs, weeks +2..+5; (3) five-week sum on the mean basis (week +1 identical on both sides). Pooled, by season, by position, by weeks ahead (2-3, 4-5) and for starters. RULE: `the line estimate helps` if protocol.verdict on loss 1 (subset = starters, protocol.py's defaults as they stand, the sound statement below) adopts by some path, no season is below z -2 (protocol.season_check), close pairs z >= -1 and the sum pooled and starters z >= -1; per position and for all three. If it helps, the estimate is PROPOSED for the live readers of Data.lines on weeks with no posted line (the report names each reader and which this test covers); nothing is wired or switched by this test. SOUND: a rating built from results and posted lines known before the build is a real point-in-time estimate of a game's line, and the line error is measured against the closing line on seasons the pick never saw. | 2026-12-26T06:21:31 | not run |
| line_estimate | own_game_new_line_vs_today | diagnostic | DIAGNOSTIC, never adoptable (frame, candidates and losses as the primary's): the primary's candidate values (same model, own game, nested-picked line) against what the board serves today for weeks +2..+5 (score.py's control) and against the held median lean: does the failed primary of future_same_model now pass? Its own idea if it does; never adopted from here. | 2026-12-26T06:21:31 | not run |
| line_estimate | today_method_new_line | diagnostic | DIAGNOSTIC, never adoptable (frame, candidates and losses as the primary's): (a) of the brief: today's later-week method wherever a line enters it. The worker first lists every live reader of model.Data.lines for a week with no posted line (RB/WR/TE later weeks read a neutral game, so this may be QB, K and DEF only) and scores the readers this frame can score; the rest are named as not scored. | 2026-12-26T06:21:31 | not run |
| line_estimate | each_candidate | diagnostic | DIAGNOSTIC, never adoptable (frame, candidates and losses as the primary's): every candidate at its pooled-best setting fed into the own-game values, on the same rows (R_pts, R_mkt, R_mix, with and without the pull to the mean): descriptive. | 2026-12-26T06:21:31 | not run |
| line_estimate | closing_line_ceiling | diagnostic | DIAGNOSTIC, never adoptable (frame, candidates and losses as the primary's): the frame's closing-line values (own_game_closing_lines) on the same control: the share of the ceiling the picked estimate recovers. Not point-in-time. | 2026-12-26T06:21:31 | not run |
| line_estimate | mkt_incl_current_week | diagnostic | DIAGNOSTIC, never adoptable (frame, candidates and losses as the primary's): R_mkt also reading week w0's and w0+1's posted lines (closing lines stand in for the line posted at build, so not strictly point-in-time): descriptive only. | 2026-12-26T06:21:31 | not run |
