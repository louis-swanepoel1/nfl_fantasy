# Delivery: what a player scores of his published later weeks (2 Dec 2026)

**Question** (`BACKLOG.md` §3, "Healthy players don't deliver every later week either"): every later week of a rest of season counts the player's level in full. How much of it does he score, zeros included, and should later weeks carry a factor?

Script: `scripts/research_delivery.py` (numpy, offline; `build` 80 s, `score` 6 s, `params`). Numbers: `reports/research_delivery.json`. Shipped, **not wired**: `scripts/delivery.py` (stdlib; the table and `delivery(position, horizon, state)`), `tests/test_delivery.py`.

## Verdict

- **Measured.** A player expected to play this week scores 92% of his published number next week and 85% five weeks on (QB 79%, WR 82%, RB 86%, TE 87%, K 87%, DEF 100%). The backlog's "91% → 78%" is right at +1 and too low at +5: 78% is not reproduced (83% for players at level 8+, 80% in 2021 alone).
- **It is availability, not level.** The share of published points in weeks he played falls 0.93 → 0.85; in the weeks he plays he scores 1.00 of the published mean at every horizon. So d is, to within 3%, "the chance a healthy player plays week +h": the healthy-player counterpart of the return curve.
- **As a change to later-week values it passes both adoption paths as a level correction:** level × d(horizon) against level, weeks +1 to +5, 102,264 player-weeks: absolute error +3.64% (z 23.3; z 16.6 with team-season clusters), every season, 2026 +3.14%; squared error, the score a mean is graded on, +2.97% (z 8.9; 5.9), every season, 2026 +1.86%. Five-week sums: +4.0% / +6.8% (z 7.8 / 5.9).
- **It is only a level shift. It reorders nobody usefully.** Position cells add nothing on error (−0.01%, z −0.3) and state cells are worse on absolute error (−0.08%, z −4.0). On five-week sums the rank correlation with what was scored does not move (0.6420 → 0.6420 for RB/WR/TE in one pool), the factor flips 0.2–2.8% of pairs, and it gets the flipped pairs right 46–52% of the time: a coin flip. No pickup-against-drop or start/sit order within a position is improved.
- **Returners:** they deliver less (0.82 next week, 0.74 at +5, against 0.94 and 0.86 for a healthy player who played), and a returner cell passes the sound-and-not-harmful path on error (+0.11% over the position table, z 9.5; returner rows +1.10%, z 10.4; 2026 +0.05%). **But it orders players worse:** among WRs at level 6+ the pairs it flips are right 44.8% ± 1.3 of the time, and the rank correlation for rosterable RB/WR/TE falls 0.0017 (z −3.0). A returner's shortfall is a minority who miss weeks again; the typical returner outscores the neighbour he would be demoted below (as `reports/research_2026_12_01.md`: returners from injury beat our projection). **Not recommended**, though the letter of the sound path would take it: the owner or the reviewer should decide.
- **Recommendation for the wiring job:** `delivery(position, horizon)` with no state, applied to later-week means **in sums only** — where a level matters because the other side isn't scaled the same way: this week against later weeks (stream or hold, claim now or wait), a healthy player against one priced by the return curve (why "half" beat the curve on points), K/DEF against a bench player (DEF 0.98, QB 0.80 at +5), team totals and league odds (bias per player-week +1.12 → −0.10 points), bids. Don't use the state cells; don't expect any change in who ranks above whom within a position.

## What was compared

- **Rows.** Every origin week w0 of 2021–26 (2021–25 Weeks 2–16, 2026 Weeks 2–10) and every player with a matrix row; own_model fitted only on rows before (season, w0), as the walk-forward and `research_later_weeks.py`. 2020 levels are fitted on 2020 itself and only ever train the factor. 47,303 origin rows; the rows rebuilt today match the paused job's cache exactly (max level difference 0.0).
- **The published number** (the offline equivalent of `model.Ctx.ros_live`, all means, since later weeks feed sums):
  - RB/WR/TE: `Ctx.skill_ros_live` as written: next week our model's mean on that game's real lines (N); every week after `later_weeks.later_value(N, neutral)` = (N + our model on a neutral game) / 2, held flat; byes not counted.
  - QB/K/DEF: this week's mean held flat. **This is an approximation**: the board moves a QB's weeks by the component model's ratio (0.75–1.30) from next week's value, and K/DEF by `waivers.kdef_ros_live`. Both move weeks around a level; neither changes how often he plays.
  - No 0.1 rounding; no absence pricing (see the population).
- **Scored:** league points on Sleeper's stat lines in week w0 + h, any team, **0 when he didn't play**. Horizon h is weeks ahead; a week his team (at w0) has no game is skipped.
- **Population the factor is for:** level 3+, chance of playing this week 0.5+, and not priced by an absence rule at w0 (not listed Out or Doubtful, not on a reserve list, no Out/Doubtful/IR return state). Those rows belong to the return curve; they are shown below for reference only.
- **States, known before kickoff:** returner (one of his first three team games after `om_back`), Questionable (this week's listing), starter / backup (last-four snap share ≥ 0.5 RB, 0.65 WR, 0.6 TE; QB the expected starter; K and DEF always starters). Thresholds were set before looking. 45% of RB, 55% of WR and 63% of TE rows are starters (QB: 99.8%, so the QB backup cell is the position's value).
- **Median or mean.** The published later weeks are means at every position (this week's card shows the median at QB/RB/WR/TE). Ratios are sums of points over sums of published points, so mean against mean. At h = 0 the same ratio is 0.97 with 0.99 in weeks played: the mean is calibrated, and the missing 3% is this week's chance of playing, which the board already applies. 58% of played weeks score under the published mean at every horizon (the median sits below the mean); with zeros that is 61% at +1 and 64% at +5. **So part of any absolute-error gain is the mean being pulled toward the median**: on the weeks he played, level × d still gains +1.5% on absolute error and loses 2.8% on squared error. The squared-error column is the like-for-like test of a mean.
- **SEs:** paired on identical rows, clustered by the target team-game (season, week, team); seasons pooled by `protocol.pooled`. The same target game is seen from up to five origins, all in one cluster. Runs of missed games by one player cross team-games, so the pooled results were re-run with team-season clusters (z 23.3 → 16.6 and 8.9 → 5.9) and the five-week sums use them.

## The fit

`delivery.fit`: d = points scored / points published per cell, shrunk state → position × horizon → horizon, each step with 3,000 published points (about 300 player-weeks) on the parent. No player terms; sums only. In the test each season's table is fitted on the seasons before it (2021's on 2020 alone). Prior 1,000 / 3,000 / 10,000 changes nothing (position table +3.59 / +3.63 / +3.67%; returner cell +0.15 / +0.11 / +0.06%; full state −0.04 / −0.08 / −0.08%).

The shipped table is fitted on every season 2020–26. `delivery()` returns 1.0 for the current week, the +5 value beyond +5 (not measured), and the position's value for an unknown state.

## Tables

### Scored / published, by weeks ahead (expected to play, level 3+, no absence rule; 2021-26)

| | n at +1 | this week | +1 | +2 | +3 | +4 | +5 |
|---|---|---|---|---|---|---|---|
| QB | 2260 | 0.96 ±0.01 | 0.89 ±0.01 | 0.86 ±0.01 | 0.84 ±0.02 | 0.80 ±0.02 | 0.79 ±0.02 |
| RB | 5199 | 0.98 ±0.01 | 0.93 ±0.01 | 0.91 ±0.01 | 0.88 ±0.01 | 0.86 ±0.01 | 0.86 ±0.01 |
| WR | 8863 | 0.95 ±0.01 | 0.90 ±0.01 | 0.87 ±0.01 | 0.84 ±0.01 | 0.82 ±0.01 | 0.82 ±0.01 |
| TE | 3248 | 0.99 ±0.01 | 0.96 ±0.01 | 0.93 ±0.02 | 0.91 ±0.02 | 0.89 ±0.02 | 0.87 ±0.02 |
| K | 2284 | 0.97 ±0.01 | 0.95 ±0.01 | 0.92 ±0.01 | 0.91 ±0.01 | 0.88 ±0.02 | 0.87 ±0.02 |
| DEF | 2307 | 0.99 ±0.02 | 0.97 ±0.02 | 0.98 ±0.02 | 1.00 ±0.02 | 0.98 ±0.02 | 1.00 ±0.02 |
| all | 24161 | 0.97 ±0.01 | 0.92 ±0.01 | 0.90 ±0.01 | 0.88 ±0.01 | 0.85 ±0.01 | 0.85 ±0.01 |

### The same, split: share of the published points in weeks he played | scored / published when he played

| | this week | +1 | +2 | +3 | +4 | +5 |
|---|---|---|---|---|---|---|
| QB | 0.96 \| 1.00 | 0.90 \| 0.99 | 0.86 \| 1.00 | 0.84 \| 0.99 | 0.82 \| 0.98 | 0.80 \| 0.99 |
| RB | 0.97 \| 1.00 | 0.92 \| 1.02 | 0.88 \| 1.03 | 0.86 \| 1.03 | 0.84 \| 1.02 | 0.83 \| 1.03 |
| WR | 0.97 \| 0.98 | 0.92 \| 0.98 | 0.89 \| 0.98 | 0.87 \| 0.97 | 0.85 \| 0.96 | 0.84 \| 0.97 |
| TE | 0.98 \| 1.00 | 0.93 \| 1.02 | 0.91 \| 1.03 | 0.88 \| 1.03 | 0.86 \| 1.03 | 0.85 \| 1.02 |
| K | 0.97 \| 1.01 | 0.94 \| 1.01 | 0.92 \| 1.00 | 0.90 \| 1.00 | 0.89 \| 0.99 | 0.89 \| 0.98 |
| DEF | 1.00 \| 0.99 | 1.00 \| 0.97 | 1.00 \| 0.98 | 1.00 \| 1.00 | 1.00 \| 0.98 | 1.00 \| 1.00 |
| all | 0.97 \| 0.99 | 0.93 \| 1.00 | 0.90 \| 1.00 | 0.88 \| 1.00 | 0.86 \| 0.99 | 0.85 \| 1.00 |

### By state at week W (level 3+; scored / published ± SE, n at +1; play share \| when played at +3)


**healthy and playing**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 1954 | 0.93 ±0.01 | 0.89 ±0.02 | 0.86 ±0.02 | 0.83 ±0.02 | 0.82 ±0.02 | 0.86 \| 1.00 |
| RB | 4191 | 0.96 ±0.01 | 0.93 ±0.01 | 0.89 ±0.01 | 0.87 ±0.01 | 0.87 ±0.01 | 0.86 \| 1.04 |
| WR | 6885 | 0.92 ±0.01 | 0.88 ±0.01 | 0.85 ±0.01 | 0.84 ±0.01 | 0.83 ±0.01 | 0.88 \| 0.96 |
| TE | 2599 | 0.96 ±0.02 | 0.94 ±0.02 | 0.92 ±0.02 | 0.90 ±0.02 | 0.89 ±0.02 | 0.89 \| 1.04 |
| K | 2207 | 0.97 ±0.01 | 0.94 ±0.01 | 0.93 ±0.01 | 0.90 ±0.02 | 0.89 ±0.02 | 0.92 \| 1.00 |
| DEF | 2307 | 0.97 ±0.02 | 0.98 ±0.02 | 1.00 ±0.02 | 0.98 ±0.02 | 1.00 ±0.02 | 1.00 \| 1.00 |
| all | 20143 | 0.94 ±0.01 | 0.91 ±0.01 | 0.89 ±0.01 | 0.87 ±0.01 | 0.86 ±0.01 | 0.89 \| 1.00 |

**starter**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 1943 | 0.93 ±0.01 | 0.89 ±0.02 | 0.87 ±0.02 | 0.83 ±0.02 | 0.82 ±0.02 | 0.87 \| 1.00 |
| RB | 1982 | 0.96 ±0.01 | 0.92 ±0.02 | 0.88 ±0.02 | 0.86 ±0.02 | 0.85 ±0.02 | 0.87 \| 1.02 |
| WR | 4068 | 0.92 ±0.01 | 0.88 ±0.01 | 0.85 ±0.01 | 0.84 ±0.01 | 0.82 ±0.01 | 0.89 \| 0.96 |
| TE | 1708 | 0.98 ±0.02 | 0.96 ±0.02 | 0.94 ±0.02 | 0.91 ±0.02 | 0.90 ±0.02 | 0.89 \| 1.05 |
| K | 2207 | 0.97 ±0.01 | 0.94 ±0.01 | 0.93 ±0.01 | 0.90 ±0.02 | 0.89 ±0.02 | 0.92 \| 1.00 |
| DEF | 2307 | 0.97 ±0.02 | 0.98 ±0.02 | 1.00 ±0.02 | 0.98 ±0.02 | 1.00 ±0.02 | 1.00 \| 1.00 |
| all | 14215 | 0.95 ±0.01 | 0.91 ±0.01 | 0.89 ±0.01 | 0.87 ±0.01 | 0.86 ±0.01 | 0.90 \| 1.00 |

**backup**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 11 | 0.94 ±0.48 | 0.85 ±0.46 | 0.28 ±0.20 | 0.30 ±0.24 | 0.86 ±0.41 | 0.22 \| 1.31 |
| RB | 2209 | 0.96 ±0.02 | 0.93 ±0.02 | 0.91 ±0.02 | 0.89 ±0.02 | 0.89 ±0.02 | 0.85 \| 1.07 |
| WR | 2817 | 0.91 ±0.02 | 0.87 ±0.02 | 0.84 ±0.02 | 0.83 ±0.02 | 0.84 ±0.02 | 0.86 \| 0.97 |
| TE | 891 | 0.90 ±0.03 | 0.88 ±0.04 | 0.89 ±0.04 | 0.89 ±0.04 | 0.87 ±0.04 | 0.88 \| 1.01 |
| all | 5928 | 0.93 ±0.01 | 0.90 ±0.01 | 0.87 ±0.01 | 0.86 ±0.01 | 0.87 ±0.01 | 0.86 \| 1.02 |

**Questionable**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 57 | 0.80 ±0.10 | 0.94 ±0.11 | 0.69 ±0.09 | 0.82 ±0.11 | 0.89 ±0.12 | 0.79 \| 0.87 |
| RB | 231 | 0.82 ±0.05 | 0.89 ±0.06 | 0.93 ±0.06 | 0.88 ±0.07 | 0.82 ±0.07 | 0.87 \| 1.08 |
| WR | 400 | 0.84 ±0.04 | 0.85 ±0.04 | 0.86 ±0.04 | 0.82 ±0.04 | 0.80 ±0.05 | 0.83 \| 1.04 |
| TE | 113 | 0.82 ±0.08 | 0.84 ±0.09 | 0.78 ±0.09 | 0.87 ±0.09 | 0.80 ±0.09 | 0.81 \| 0.96 |
| K | 39 | 0.86 ±0.13 | 0.72 ±0.12 | 0.90 ±0.15 | 0.71 ±0.13 | 0.75 ±0.14 | 0.77 \| 1.16 |
| all | 840 | 0.83 ±0.03 | 0.87 ±0.03 | 0.85 ±0.03 | 0.84 ±0.03 | 0.81 ±0.03 | 0.83 \| 1.02 |

**returner (first 3 games back)**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 230 | 0.62 ±0.05 | 0.67 ±0.05 | 0.69 ±0.06 | 0.61 ±0.06 | 0.55 ±0.06 | 0.70 \| 0.99 |
| RB | 760 | 0.81 ±0.03 | 0.79 ±0.03 | 0.80 ±0.04 | 0.80 ±0.04 | 0.81 ±0.04 | 0.83 \| 0.96 |
| WR | 1557 | 0.84 ±0.02 | 0.83 ±0.02 | 0.80 ±0.02 | 0.77 ±0.03 | 0.76 ±0.03 | 0.83 \| 0.96 |
| TE | 538 | 0.97 ±0.05 | 0.90 ±0.04 | 0.86 ±0.04 | 0.82 ±0.04 | 0.74 ±0.05 | 0.87 \| 0.99 |
| all | 3085 | 0.82 ±0.02 | 0.81 ±0.02 | 0.79 ±0.02 | 0.76 ±0.02 | 0.74 ±0.02 | 0.82 \| 0.97 |

**did not play, no listing**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 60 | 0.08 ±0.04 | 0.22 ±0.08 | 0.20 ±0.08 | 0.14 ±0.06 | 0.28 ±0.09 | 0.28 \| 0.70 |
| RB | 74 | 0.44 ±0.09 | 0.55 ±0.11 | 0.58 ±0.13 | 0.47 ±0.09 | 0.59 ±0.14 | 0.56 \| 1.04 |
| WR | 129 | 0.50 ±0.09 | 0.47 ±0.08 | 0.55 ±0.11 | 0.50 ±0.10 | 0.53 ±0.11 | 0.60 \| 0.92 |
| TE | 19 | 0.44 ±0.18 | 0.40 ±0.17 | 0.65 ±0.19 | 0.60 ±0.20 | 0.78 ±0.23 | 0.66 \| 0.99 |
| K | 144 | 0.12 ±0.03 | 0.13 ±0.04 | 0.13 ±0.04 | 0.21 ±0.05 | 0.19 ±0.05 | 0.21 \| 0.59 |
| all | 426 | 0.25 ±0.03 | 0.30 ±0.04 | 0.31 ±0.04 | 0.30 ±0.04 | 0.36 ±0.04 | 0.37 \| 0.84 |

**absent, Out or Doubtful, not on a reserve list (priced by the return curve)**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 26 | 0.65 ±0.13 | 0.56 ±0.16 | 0.45 ±0.13 | 0.89 ±0.14 | 0.69 ±0.21 | 0.62 \| 0.72 |
| RB | 355 | 0.58 ±0.04 | 0.69 ±0.04 | 0.82 ±0.05 | 0.88 ±0.05 | 0.95 ±0.05 | 0.79 \| 1.04 |
| WR | 664 | 0.58 ±0.03 | 0.82 ±0.04 | 0.86 ±0.04 | 0.90 ±0.04 | 0.92 ±0.05 | 0.74 \| 1.16 |
| TE | 209 | 0.69 ±0.06 | 0.95 ±0.08 | 0.99 ±0.08 | 1.10 ±0.09 | 1.16 ±0.10 | 0.83 \| 1.19 |
| K | 23 | 0.29 ±0.12 | 0.31 ±0.11 | 0.40 ±0.10 | 0.55 ±0.15 | 0.60 ±0.14 | 0.71 \| 0.57 |
| all | 1277 | 0.60 ±0.02 | 0.78 ±0.03 | 0.84 ±0.03 | 0.91 ±0.03 | 0.94 ±0.03 | 0.76 \| 1.10 |

**absent, reserve list (later weeks count 0)**

| | n at +1 | +1 | +2 | +3 | +4 | +5 | +3 split |
|---|---|---|---|---|---|---|---|
| QB | 16 | 0.16 ±0.15 | -0.01 ±0.01 | 0.11 ±0.12 | 0.36 ±0.25 | 0.80 ±0.38 | 0.08 \| 1.40 |
| RB | 483 | 0.15 ±0.03 | 0.23 ±0.03 | 0.33 ±0.04 | 0.46 ±0.05 | 0.50 ±0.05 | 0.28 \| 1.18 |
| WR | 562 | 0.11 ±0.02 | 0.20 ±0.03 | 0.30 ±0.04 | 0.43 ±0.05 | 0.50 ±0.05 | 0.20 \| 1.53 |
| TE | 188 | 0.14 ±0.04 | 0.32 ±0.06 | 0.36 ±0.07 | 0.55 ±0.10 | 0.75 ±0.13 | 0.29 \| 1.22 |
| K | 51 | 0.00 ±0.00 | 0.04 ±0.04 | 0.14 ±0.07 | 0.22 ±0.09 | 0.35 ±0.11 | 0.24 \| 0.59 |
| all | 1300 | 0.13 ±0.02 | 0.22 ±0.02 | 0.31 ±0.02 | 0.45 ±0.03 | 0.53 ±0.04 | 0.25 \| 1.27 |

### The fitted table (every season 2020-26; what scripts/delivery.py holds)

| | state | +1 | +2 | +3 | +4 | +5 |
|---|---|---|---|---|---|---|
| every position | all | 0.919 | 0.896 | 0.875 | 0.854 | 0.847 |
| QB | all | 0.894 | 0.865 | 0.842 | 0.814 | 0.801 |
| QB | starter | 0.914 | 0.874 | 0.850 | 0.825 | 0.812 |
| QB | backup | 0.899 | 0.866 | 0.837 | 0.812 | 0.803 |
| QB | questionable | 0.867 | 0.887 | 0.822 | 0.817 | 0.807 |
| QB | returner | 0.755 | 0.776 | 0.783 | 0.714 | 0.693 |
| RB | all | 0.921 | 0.899 | 0.873 | 0.850 | 0.848 |
| RB | starter | 0.943 | 0.905 | 0.874 | 0.846 | 0.845 |
| RB | backup | 0.937 | 0.917 | 0.890 | 0.865 | 0.871 |
| RB | questionable | 0.893 | 0.911 | 0.868 | 0.839 | 0.833 |
| RB | returner | 0.827 | 0.838 | 0.832 | 0.831 | 0.813 |
| WR | all | 0.906 | 0.877 | 0.851 | 0.832 | 0.827 |
| WR | starter | 0.924 | 0.890 | 0.862 | 0.848 | 0.840 |
| WR | backup | 0.898 | 0.866 | 0.841 | 0.826 | 0.829 |
| WR | questionable | 0.878 | 0.866 | 0.868 | 0.814 | 0.796 |
| WR | returner | 0.856 | 0.848 | 0.813 | 0.785 | 0.782 |
| TE | all | 0.943 | 0.923 | 0.904 | 0.887 | 0.868 |
| TE | starter | 0.961 | 0.944 | 0.923 | 0.898 | 0.888 |
| TE | backup | 0.907 | 0.903 | 0.901 | 0.899 | 0.875 |
| TE | questionable | 0.932 | 0.916 | 0.885 | 0.889 | 0.854 |
| TE | returner | 0.952 | 0.901 | 0.875 | 0.857 | 0.822 |
| K | all | 0.943 | 0.915 | 0.901 | 0.873 | 0.866 |
| K | starter | 0.945 | 0.918 | 0.903 | 0.876 | 0.870 |
| K | backup | 0.943 | 0.915 | 0.901 | 0.873 | 0.866 |
| K | questionable | 0.948 | 0.909 | 0.911 | 0.870 | 0.863 |
| K | returner | 0.943 | 0.915 | 0.901 | 0.873 | 0.866 |
| DEF | all | 0.968 | 0.973 | 0.984 | 0.968 | 0.975 |
| DEF | starter | 0.974 | 0.983 | 1.000 | 0.986 | 0.997 |
| DEF | backup | 0.968 | 0.973 | 0.984 | 0.968 | 0.975 |
| DEF | questionable | 0.968 | 0.973 | 0.984 | 0.968 | 0.975 |
| DEF | returner | 0.968 | 0.973 | 0.984 | 0.968 | 0.975 |

### Test, weeks +1 to +5, level x d against level: absolute error (the house objective)

| change | gain | z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | W/T | 2-SE path | sound path | targeted z | bias |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% | 0.0 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | 6 | no | yes | 0.0 | 1.117 |
| uniform | +3.64% | 23.3 | +4.44 | +4.01 | +3.60 | +2.90 | +3.72 | +3.14 | 6 | yes | yes | 20.96 | -0.091 |
| pos | +3.63% | 21.31 | +4.68 | +3.86 | +3.73 | +2.69 | +3.72 | +3.05 | 6 | yes | yes | 19.92 | -0.102 |
| pos+returner | +3.73% | 21.49 | +4.80 | +4.01 | +3.84 | +2.75 | +3.85 | +3.10 | 6 | yes | yes | 18.73 | -0.136 |
| state | +3.55% | 21.53 | +4.67 | +3.72 | +3.63 | +2.60 | +3.66 | +2.99 | 6 | yes | yes | 18.64 | -0.049 |
| pos over uniform | -0.01% | -0.33 | +0.26 | -0.16 | +0.14 | -0.22 | -0.01 | -0.09 | 4 | no | yes | 6.77 |  |
| pos+returner over pos | +0.11% | 9.5 | +0.13 | +0.16 | +0.11 | +0.06 | +0.14 | +0.05 | 6 | no | yes | 10.44 |  |
| state over pos | -0.08% | -3.95 | -0.02 | -0.15 | -0.10 | -0.09 | -0.05 | -0.06 | 1 | no | no: pooled z -3.95; 2026 z -1.06 | 10.79 |  |

| change | +1 | +2 | +3 | +4 | +5 | returners | Questionable | weeks he played |
|---|---|---|---|---|---|---|---|---|
| uniform | +2.39% (z 19.6) | +3.14% (z 20.7) | +3.74% (z 20.8) | +4.76% (z 22.3) | +4.90% (z 21.4) | +5.34% (z 20.0) | +3.79% (z 8.3) | +1.50% (z 8.3) |
| pos | +2.36% (z 17.9) | +3.09% (z 18.7) | +3.80% (z 19.2) | +4.76% (z 20.5) | +4.91% (z 19.6) | +5.72% (z 19.1) | +3.85% (z 7.6) | +1.19% (z 6.1) |
| pos+returner | +2.51% (z 18.1) | +3.15% (z 18.7) | +3.88% (z 19.2) | +4.87% (z 20.6) | +5.03% (z 19.7) | +6.76% (z 17.6) | +3.85% (z 7.6) | +1.19% (z 6.0) |
| state | +2.37% (z 19.4) | +3.00% (z 18.4) | +3.70% (z 18.7) | +4.64% (z 20.3) | +4.79% (z 19.3) | +6.76% (z 17.6) | +4.06% (z 7.4) | +1.11% (z 5.8) |
| pos over uniform | | | | | | +0.41% (z 7.5) | +0.06% (z 0.7) | |
| pos+returner over pos | | | | | | +1.10% (z 10.4) | +0.00% (z 0.0) | |
| state over pos | | | | | | +1.10% (z 10.4) | +0.22% (z 3.2) | |

| by position | uniform | pos | pos+returner | state | pos: W/T | pos: 2026 (z) | pos: 2-SE | pos: sound |
|---|---|---|---|---|---|---|---|---|
| QB | +2.81% (z 6.3) | +2.83% (z 5.0) | +2.96% (z 5.1) | +2.98% (z 5.4) | 6 | 0.99 (0.59) | yes | yes |
| RB | +3.95% (z 13.8) | +4.46% (z 13.4) | +4.54% (z 13.4) | +4.33% (z 12.8) | 6 | 2.97 (3.35) | yes | yes |
| WR | +4.65% (z 21.2) | +4.72% (z 20.7) | +4.89% (z 20.9) | +4.69% (z 21.8) | 6 | 4.74 (6.33) | yes | yes |
| TE | +3.39% (z 10.0) | +3.08% (z 10.6) | +3.12% (z 10.6) | +3.01% (z 11.3) | 6 | 3.17 (3.89) | yes | yes |
| K | +1.85% (z 3.9) | +1.75% (z 4.6) | +1.75% (z 4.6) | +1.71% (z 4.7) | 6 | 1.77 (1.63) | yes | yes |
| DEF | +1.91% (z 5.2) | +0.62% (z 6.5) | +0.62% (z 6.5) | +0.07% (z 2.1) | 6 | 0.66 (2.89) | yes | yes |

| 5-week sums (team-season clusters) | gain | z | W/T | 2026 |
|---|---|---|---|---|
| control | +0.00% | 0.0 | 6 | 0.0 (z 0.0) |
| uniform | +4.00% | 7.79 | 6 | 2.88 (z 1.87) |
| pos | +3.97% | 6.91 | 6 | 2.85 (z 1.68) |
| pos+returner | +4.06% | 6.94 | 6 | 2.93 (z 1.7) |
| state | +3.94% | 7.11 | 6 | 2.96 (z 1.84) |

### Test, weeks +1 to +5, level x d against level: squared error (the score a mean is graded on)

| change | gain | z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | W/T | 2-SE path | sound path | targeted z | bias |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% | 0.0 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | 6 | no | yes | 0.0 | 1.117 |
| uniform | +2.97% | 8.93 | +5.77 | +2.99 | +2.53 | +1.44 | +2.98 | +1.86 | 6 | yes | yes | 10.3 | -0.091 |
| pos | +2.93% | 7.64 | +6.33 | +2.77 | +2.72 | +0.94 | +2.95 | +1.58 | 6 | yes | yes | 9.69 | -0.102 |
| pos+returner | +2.97% | 7.64 | +6.45 | +2.78 | +2.73 | +0.87 | +3.08 | +1.63 | 6 | yes | yes | 8.42 | -0.136 |
| state | +2.96% | 7.99 | +6.42 | +2.69 | +2.79 | +0.89 | +2.96 | +1.71 | 6 | yes | yes | 8.23 | -0.049 |
| pos over uniform | -0.04% | -0.57 | +0.59 | -0.23 | +0.19 | -0.51 | -0.04 | -0.28 | 3 | no | no: 2026 z -1.22 | 4.23 |  |
| pos+returner over pos | +0.05% | 2.13 | +0.13 | +0.01 | +0.01 | -0.07 | +0.13 | +0.05 | 5 | no | yes | 2.15 |  |
| state over pos | +0.03% | 0.82 | +0.09 | -0.08 | +0.07 | -0.04 | +0.01 | +0.13 | 6 | no | yes | 1.77 |  |

| change | +1 | +2 | +3 | +4 | +5 | returners | Questionable | weeks he played |
|---|---|---|---|---|---|---|---|---|
| uniform | +1.42% (z 5.7) | +2.28% (z 7.3) | +3.19% (z 8.4) | +4.46% (z 10.0) | +4.64% (z 9.7) | +5.74% (z 9.8) | +3.82% (z 4.4) | -2.79% (z -7.4) |
| pos | +1.34% (z 4.7) | +2.24% (z 6.2) | +3.21% (z 7.3) | +4.44% (z 8.7) | +4.70% (z 8.5) | +6.34% (z 9.4) | +3.81% (z 3.8) | -3.60% (z -8.3) |
| pos+returner | +1.45% (z 4.8) | +2.25% (z 6.1) | +3.19% (z 7.2) | +4.48% (z 8.6) | +4.78% (z 8.5) | +6.83% (z 7.8) | +3.81% (z 3.8) | -3.77% (z -8.6) |
| state | +1.57% (z 6.0) | +2.25% (z 6.3) | +3.15% (z 7.2) | +4.38% (z 8.7) | +4.66% (z 8.5) | +6.83% (z 7.8) | +3.63% (z 3.4) | -3.53% (z -8.4) |
| pos over uniform | | | | | | +0.63% (z 5.1) | -0.02% (z -0.1) | |
| pos+returner over pos | | | | | | +0.52% (z 2.1) | +0.00% (z 0.0) | |
| state over pos | | | | | | +0.52% (z 2.1) | -0.19% (z -1.5) | |

| by position | uniform | pos | pos+returner | state | pos: W/T | pos: 2026 (z) | pos: 2-SE | pos: sound |
|---|---|---|---|---|---|---|---|---|
| QB | +4.76% (z 6.0) | +4.48% (z 4.4) | +4.73% (z 4.6) | +4.85% (z 5.0) | 6 | -0.47 (-0.15) | no | yes |
| RB | +2.52% (z 4.5) | +2.41% (z 3.7) | +2.38% (z 3.6) | +2.36% (z 3.5) | 5 | 1.31 (0.79) | yes | yes |
| WR | +3.40% (z 7.7) | +3.38% (z 7.3) | +3.37% (z 7.2) | +3.29% (z 7.7) | 6 | 3.0 (1.95) | yes | yes |
| TE | +1.19% (z 1.9) | +1.34% (z 2.4) | +1.32% (z 2.4) | +1.42% (z 2.8) | 6 | 1.77 (1.14) | yes | yes |
| K | +2.06% (z 2.5) | +2.23% (z 3.5) | +2.23% (z 3.5) | +2.22% (z 3.6) | 6 | 3.62 (1.99) | yes | yes |
| DEF | -0.24% (z -0.4) | +0.29% (z 1.7) | +0.29% (z 1.7) | +0.01% (z 0.1) | 6 | 0.61 (1.49) | no | yes |

| 5-week sums (team-season clusters) | gain | z | W/T | 2026 |
|---|---|---|---|---|
| control | +0.00% | 0.0 | 6 | 0.0 (z 0.0) |
| uniform | +6.81% | 5.92 | 6 | 4.07 (z 1.16) |
| pos | +6.69% | 4.93 | 6 | 3.41 (z 0.83) |
| pos+returner | +6.79% | 4.94 | 6 | 3.56 (z 0.86) |
| state | +6.77% | 5.17 | 6 | 3.76 (z 0.98) |

### Does it reorder players? (5-week sums, per origin week)

| factor | pool | rows | rank corr, level | with d | gain (z) | pairs flipped | flipped pairs d gets right |
|---|---|---|---|---|---|---|---|
| uniform | RB/WR/TE one pool | all | 0.6420 | 0.6419 | -0.00012 (-1.52) | 3627 of 1737390 (0.21%) | 48.7% ±0.9 |
| uniform | RB/WR/TE one pool | level 6+ a week | 0.5314 | 0.5312 | -0.00025 (-1.39) | 2445 of 764723 (0.32%) | 48.0% ±1.2 |
| uniform | QB | all | 0.4853 | 0.4834 | -0.00196 (-2.53) | 119 of 28794 (0.41%) | 41.2% ±4.6 |
| uniform | QB | level 6+ a week | 0.4845 | 0.4825 | -0.00198 (-2.53) | 119 of 28739 (0.41%) | 41.2% ±4.6 |
| uniform | RB | all | 0.6331 | 0.6330 | -0.00005 (-0.21) | 299 of 152669 (0.20%) | 51.8% ±2.7 |
| uniform | RB | level 6+ a week | 0.5235 | 0.5235 | +0.00000 (0.01) | 225 of 76925 (0.29%) | 54.5% ±3.3 |
| uniform | WR | all | 0.6619 | 0.6618 | -0.00010 (-0.75) | 957 of 460172 (0.21%) | 47.5% ±1.8 |
| uniform | WR | level 6+ a week | 0.5602 | 0.5597 | -0.00045 (-1.83) | 631 of 202016 (0.31%) | 45.2% ±2.0 |
| uniform | TE | all | 0.5705 | 0.5711 | +0.00061 (1.38) | 138 of 59864 (0.23%) | 55.5% ±4.5 |
| uniform | TE | level 6+ a week | 0.3695 | 0.3725 | +0.00299 (2.84) | 86 of 20484 (0.42%) | 63.5% ±5.1 |
| uniform | K | all | 0.2831 | 0.2840 | +0.00086 (0.62) | 192 of 29375 (0.65%) | 53.8% ±4.7 |
| uniform | K | level 6+ a week | 0.2801 | 0.2808 | +0.00066 (0.46) | 189 of 27556 (0.69%) | 53.0% ±4.8 |
| uniform | DEF | all | 0.1258 | 0.1250 | -0.00077 (-0.58) | 145 of 29930 (0.48%) | 45.8% ±5.0 |
| uniform | DEF | level 6+ a week | 0.1376 | 0.1371 | -0.00045 (-0.28) | 126 of 20915 (0.60%) | 46.4% ±5.2 |
| pos | RB/WR/TE one pool | all | 0.6420 | 0.6420 | -0.00000 (-0.01) | 18824 of 1737390 (1.08%) | 50.0% ±0.6 |
| pos | RB/WR/TE one pool | level 6+ a week | 0.5314 | 0.5303 | -0.00116 (-2.2) | 12986 of 764723 (1.70%) | 49.1% ±0.7 |
| pos | QB | all | 0.4853 | 0.4829 | -0.00245 (-2.38) | 185 of 28794 (0.64%) | 42.2% ±4.0 |
| pos | QB | level 6+ a week | 0.4845 | 0.4820 | -0.00247 (-2.39) | 185 of 28739 (0.64%) | 42.2% ±4.0 |
| pos | RB | all | 0.6331 | 0.6331 | +0.00004 (0.18) | 372 of 152669 (0.24%) | 52.2% ±2.3 |
| pos | RB | level 6+ a week | 0.5235 | 0.5237 | +0.00015 (0.35) | 276 of 76925 (0.36%) | 54.9% ±2.8 |
| pos | WR | all | 0.6619 | 0.6618 | -0.00012 (-0.9) | 958 of 460172 (0.21%) | 47.0% ±1.7 |
| pos | WR | level 6+ a week | 0.5602 | 0.5597 | -0.00049 (-1.93) | 630 of 202016 (0.31%) | 44.8% ±1.9 |
| pos | TE | all | 0.5705 | 0.5712 | +0.00071 (1.67) | 138 of 59864 (0.23%) | 55.8% ±4.6 |
| pos | TE | level 6+ a week | 0.3695 | 0.3726 | +0.00302 (2.93) | 85 of 20484 (0.41%) | 63.5% ±5.0 |
| pos | K | all | 0.2831 | 0.2838 | +0.00066 (0.43) | 189 of 29375 (0.64%) | 53.0% ±5.1 |
| pos | K | level 6+ a week | 0.2801 | 0.2805 | +0.00042 (0.27) | 186 of 27556 (0.68%) | 52.2% ±5.2 |
| pos | DEF | all | 0.1258 | 0.1254 | -0.00038 (-0.82) | 17 of 29930 (0.06%) | 23.5% ±11.1 |
| pos | DEF | level 6+ a week | 0.1376 | 0.1371 | -0.00052 (-0.82) | 17 of 20915 (0.08%) | 23.5% ±11.1 |
| pos+returner | RB/WR/TE one pool | all | 0.6420 | 0.6420 | +0.00003 (0.1) | 23596 of 1737390 (1.36%) | 50.1% ±0.6 |
| pos+returner | RB/WR/TE one pool | level 6+ a week | 0.5314 | 0.5297 | -0.00171 (-2.98) | 15441 of 764723 (2.02%) | 48.6% ±0.7 |
| pos+returner | QB | all | 0.4853 | 0.4860 | +0.00071 (0.26) | 446 of 28794 (1.55%) | 50.2% ±3.5 |
| pos+returner | QB | level 6+ a week | 0.4845 | 0.4852 | +0.00069 (0.25) | 446 of 28739 (1.55%) | 50.2% ±3.5 |
| pos+returner | RB | all | 0.6331 | 0.6332 | +0.00012 (0.32) | 889 of 152669 (0.58%) | 51.2% ±1.7 |
| pos+returner | RB | level 6+ a week | 0.5235 | 0.5241 | +0.00059 (0.84) | 588 of 76925 (0.76%) | 53.3% ±2.2 |
| pos+returner | WR | all | 0.6619 | 0.6617 | -0.00022 (-0.64) | 3222 of 460172 (0.70%) | 47.9% ±1.2 |
| pos+returner | WR | level 6+ a week | 0.5602 | 0.5587 | -0.00151 (-3.05) | 1816 of 202016 (0.90%) | 44.8% ±1.3 |
| pos+returner | TE | all | 0.5705 | 0.5712 | +0.00073 (1.17) | 266 of 59864 (0.44%) | 52.6% ±3.3 |
| pos+returner | TE | level 6+ a week | 0.3695 | 0.3722 | +0.00268 (2.03) | 134 of 20484 (0.65%) | 58.2% ±4.4 |
| pos+returner | K | all | 0.2831 | 0.2838 | +0.00066 (0.43) | 189 of 29375 (0.64%) | 53.0% ±5.1 |
| pos+returner | K | level 6+ a week | 0.2801 | 0.2805 | +0.00042 (0.27) | 186 of 27556 (0.68%) | 52.2% ±5.2 |
| pos+returner | DEF | all | 0.1258 | 0.1254 | -0.00038 (-0.82) | 17 of 29930 (0.06%) | 23.5% ±11.1 |
| pos+returner | DEF | level 6+ a week | 0.1376 | 0.1371 | -0.00052 (-0.82) | 17 of 20915 (0.08%) | 23.5% ±11.1 |
| state | RB/WR/TE one pool | all | 0.6420 | 0.6418 | -0.00023 (-0.62) | 30596 of 1737390 (1.76%) | 49.7% ±0.5 |
| state | RB/WR/TE one pool | level 6+ a week | 0.5314 | 0.5288 | -0.00257 (-3.35) | 21487 of 764723 (2.81%) | 48.2% ±0.6 |
| state | QB | all | 0.4853 | 0.4861 | +0.00080 (0.28) | 500 of 28794 (1.74%) | 50.2% ±3.3 |
| state | QB | level 6+ a week | 0.4845 | 0.4852 | +0.00077 (0.27) | 500 of 28739 (1.74%) | 50.2% ±3.3 |
| state | RB | all | 0.6331 | 0.6319 | -0.00114 (-1.54) | 1820 of 152669 (1.19%) | 49.4% ±1.4 |
| state | RB | level 6+ a week | 0.5235 | 0.5230 | -0.00049 (-0.37) | 1274 of 76925 (1.66%) | 50.7% ±1.7 |
| state | WR | all | 0.6619 | 0.6613 | -0.00067 (-1.45) | 5033 of 460172 (1.09%) | 47.8% ±1.0 |
| state | WR | level 6+ a week | 0.5602 | 0.5582 | -0.00192 (-2.29) | 3344 of 202016 (1.65%) | 46.2% ±1.2 |
| state | TE | all | 0.5705 | 0.5713 | +0.00077 (0.89) | 471 of 59864 (0.79%) | 52.1% ±2.5 |
| state | TE | level 6+ a week | 0.3695 | 0.3711 | +0.00153 (0.75) | 258 of 20484 (1.26%) | 52.1% ±3.4 |
| state | K | all | 0.2831 | 0.2834 | +0.00034 (0.23) | 182 of 29375 (0.62%) | 51.4% ±4.9 |
| state | K | level 6+ a week | 0.2801 | 0.2802 | +0.00006 (0.04) | 179 of 27556 (0.65%) | 50.6% ±5.0 |
| state | DEF | all | 0.1258 | 0.1262 | +0.00042 (0.74) | 42 of 29930 (0.14%) | 59.5% ±7.2 |
| state | DEF | level 6+ a week | 0.1376 | 0.1379 | +0.00027 (0.36) | 39 of 20915 (0.19%) | 56.4% ±7.1 |

Reading the test tables: "uniform" = d(horizon); "pos" = d(position, horizon); "pos+returner" = the position table with the returner cell; "state" = every state cell. "X over Y" tests X against Y, not against the level. "targeted z" is the change on returner and Questionable rows together. W/T = seasons won or tied (within 1 SE). The control (d = 1) scores exactly 0.

## Other checks

- **By season** (scored / published, this week, +1 … +5): 2021 0.93, 0.88, 0.86, 0.83, 0.81, 0.80; 2024 0.98, 0.94, 0.92, 0.90, 0.89, 0.87; 2026 0.99, 0.94, 0.91, 0.89, 0.85, 0.87. 2021's level ran 5% high (one training season), so the fitted factor carries a little level bias from early seasons.
- **Filters:** without the chance-of-playing filter 0.92 → 0.84; with no level filter 0.92 → 0.86; level 8+ 0.91 → 0.83.
- **Absent players (reference; not the factor's population).** Out or Doubtful and not on a reserve list: 0.60 of the level next week, 0.78, 0.84, 0.91, 0.94 by +5, with 1.10 of the published level in the weeks they play (their level at w0 is under-stated). On a reserve list: 0.13 → 0.53. These are raw shares of the level, not a test of the return curve's price.

## Not checked

- QB, K and DEF against the board's real later-week method (see above), and a full check with a live replay.
- Beyond +5. Rest of season runs up to 15 weeks ahead; the table holds the +5 value, which is probably too high.
- The return curve with the factor on top (an Out player's later weeks × d), and whether the "hurt in his last game" family (−10.4% on points) is repaired by it. The paused job planned these re-runs; they need `returns_fit` rows.
- The effect on bids, `stakes`, league odds and trade values: nothing is wired.
- Whether d differs by week of the season (late-season rest) or by age.
- `tests.test_delivery` is not yet in `board.yml`'s gate list.

## Wired (2 Dec 2026)

Within the review's limits, in one place: `waivers.priced_ros` = the absence rule (`absence_ros`), then `waivers.delivered` (`delivery.deliver`).

- **Served:** the pooled horizon factor only (0.919, 0.896, 0.875, 0.854, 0.847, held beyond +5; this week 1.0) for QB, RB, WR, TE and K. A DEF is exactly 1.0. The position, state and returner cells stay in `delivery.TABLE` for the record (`delivery.cell`, research only).
- **Never on the return curve:** a card an absence rule priced (`p_back`, the status curve, the hurt family, reserve-list zeros) is returned as the rule left it. A healthy fill-in re-priced only for a teammate's return is delivered.
- **Keys:** `ros.weekly` (delivered), `ros.weekly_if_plays`, `ros.delivery {week: factor}`, `ros.value` and `ros.playoff_avg` on the delivered weeks, `ros.value_if_plays`, `ros.playoff_avg_if_plays`. Nothing under `p_back`.
- **If he plays:** Future lineups, bye cover and the playoff-schedule suggestion read `delivery.if_plays(ros)`. League odds, matchup odds, keeper values and this week's numbers do not read these weeks and did not move (12 boards, Week 13 snapshot).
- **Known side effects (12 boards):** a healthy pickup's gain over a drop who is priced by a return curve falls more than 10% (the drop is not scaled: Gainwell over Strange +2.9 -> +1.9); trade-chart rest-of-season points fall about 10% while keeper value stands, so keepable players move up; a one-week stream's drop cap moves at the margin (a drop at the cap can cross it either way).
