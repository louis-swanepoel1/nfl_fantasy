# Time of season: do players or groups score differently early and late? (16 Dec 2026)

Branch `claude/time-of-season`. Script: `scripts/research_time_of_season.py` (`phase`, `reliability`, `register`,
`score`, `register-base`, `score-base`, `check`). Registry: `reports/registry/research_time_of_season.jsonl`.
Owner, 16 Dec 2026: "Time of season should also be considered as an input on a separate point. Some players are
better at the end of the season vs the start, eg. Chase brown. Or vice versa."

## Verdict

- **A player's late-season lift does not repeat.** His late-minus-early miss in earlier seasons predicts this
  season's at r +0.08 for backs (95% interval −0.06 to +0.21), +0.03 for receivers (−0.08 to +0.12), +0.09 for tight
  ends (−0.07 to +0.22), +0.03 for quarterbacks (−0.26 to +0.26). None is separable from zero, and at the largest
  (RB) a back one standard deviation late-leaning (3.9 points) would earn a 0.36-point lift. Scored as an input it
  loses: RB −0.06% (z −1.4), WR −0.02% (z −1.8), TE +0.01% (z 0.4).
- **League-wide, the served numbers do not drift with the week.** Slope a week between −0.04 and +0.03 points at
  every position, none over |z| 1.1. Four group cells reached |z| 2 and were registered: lead backs late
  (−1.04, z −2.5), rookie receivers late (+0.86, z 2.2), rookie tight ends in the second half (−1.32, z −3.0),
  defences of teams out of the race late (−1.15, z −2.2). About 150 cells were read, so 7 or so at |z| 2 are
  expected by chance; about 12 showed.
- **No registered form earns accuracy.** The three skill-position primaries pass the sound path by the letter at
  zero or negative effect (−0.03% to 0.00%): the gaps are in the mean, and we are graded on the median, which is
  already right in those weeks. Not recommended, not wired.
- **Wired, off:** `own_model.ELIM_LATE_POS = ()`. On at `("DEF",)` it adds the stored `elim_late` (team eliminated,
  Week 13 on) to the Base at DEF: +0.16% (z 0.9), eliminated rows +4.05% (z 2.2, n 189). A registered diagnostic,
  level overall; the owner's call. No `FIELDS_VERSION` change and no Blend store rebuild.
- **2026 has no late rows here.** The rows on this machine grade 2026 Weeks 2–12, so every late-week result is
  2021–25 and "not worse on 2026" is untested for the late forms. Re-run at season end.
- **Chase Brown, as the check:** his late lift was 2025 only (+5.5 late against earlier weeks); 2024 ran the other
  way (−2.3). The two average +1.6, which at the measured carry-over is worth about +0.15 points late in 2026.

## 1. Residual by phase of the season, served numbers

Rolling origin 2021–26, graded rows. Served number: the strong-wind job's file (`research_strong_wind.measure`,
own_model `FIELDS_VERSION` 16): at RB, WR and TE the Blend's shipped walk-forward series, at QB, K and DEF the Base
walk; WR predates today's return-points member. Each cell: the leftover against Weeks 5–12 given the number
(points regressed on the number and phase flags, SEs clustered by team-game), its z and rows. Negative: our number
is too high. Lead groups are each week's top N by our number.

| Group | Weeks 1-4 | Weeks 13-17 | Week 18 | Over the number: 1-4 / 5-12 / 13-17 | Slope a week (1-17) |
|---|---|---|---|---|---|
| QB all | +0.13 (z +0.2), n 580 | −0.22 (z −0.5), n 875 | – | 50% / 49% / 48% | −0.043 (z −1.0) |
| QB top 12 | +0.04 (z +0.0), n 216 | −0.18 (z −0.2), n 300 | – | 48% / 49% / 48% | −0.048 (z −0.6) |
| RB all | +0.06 (z +0.3), n 1,325 | −0.02 (z −0.1), n 2,042 | −0.23 (z −0.7), n 421 | 50% / 49% / 51% | −0.002 (z −0.1) |
| RB top 24 | −0.58 (z −1.3), n 432 | −1.04 (z −2.5), n 600 | −1.67 (z −2.0), n 120 | 49% / 53% / 49% | −0.029 (z −0.7) |
| WR all | +0.29 (z +1.6), n 2,264 | +0.28 (z +1.8), n 3,213 | +0.20 (z +0.7), n 662 | 51% / 50% / 50% | +0.002 (z +0.1) |
| WR top 36 | +0.24 (z +0.6), n 648 | +0.67 (z +1.7), n 900 | −0.51 (z −0.7), n 180 | 53% / 51% / 53% | +0.025 (z +0.7) |
| TE all | −0.25 (z −1.3), n 1,030 | +0.01 (z +0.0), n 1,437 | −0.14 (z −0.4), n 300 | 46% / 49% / 51% | −0.006 (z −0.3) |
| TE top 12 | −0.19 (z −0.3), n 216 | +0.28 (z +0.5), n 300 | −1.29 (z −1.6), n 60 | 50% / 53% / 54% | −0.025 (z −0.5) |
| K all | +0.28 (z +1.3), n 550 | +0.26 (z +1.3), n 735 | – | 49% / 46% / 50% | −0.001 (z −0.1) |
| K top 12 | +0.08 (z +0.2), n 216 | +0.41 (z +1.3), n 300 | – | 49% / 48% / 53% | +0.031 (z +1.1) |
| DEF all | −0.21 (z −0.8), n 575 | −0.46 (z −1.8), n 763 | – | 49% / 50% / 49% | −0.021 (z −0.9) |
| DEF top 12 | −0.05 (z −0.1), n 216 | −0.02 (z −0.0), n 300 | – | 49% / 51% / 50% | +0.007 (z +0.1) |

- Lead backs: over the number 53% of the time in Weeks 5–12 and 49% late. The late median is right; the mid-season
  one is a little low. That is why a late step down loses (section 3).
- Week 18 is outside the fantasy season; lead receivers on teams already in score 4.5 under the number there
  (z −2.6, 64 rows), the rested-starter week.

**By season** (late leftover against Weeks 5–12; 2026 has no graded late rows)

| Group | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| QB all | −0.20 (z −0.2) | −1.84 (z −1.8) | +0.77 (z +0.8) | −0.02 (z −0.0) | −0.50 (z −0.5) | – |
| QB top 12 | +1.43 (z +0.7) | −0.18 (z −0.1) | −2.08 (z −1.2) | +0.76 (z +0.4) | −1.79 (z −1.0) | – |
| RB all | +0.12 (z +0.3) | −0.20 (z −0.5) | +0.26 (z +0.6) | −0.02 (z −0.1) | +0.18 (z +0.4) | – |
| RB top 24 | −1.61 (z −1.6) | −2.27 (z −2.6) | −0.47 (z −0.5) | −0.41 (z −0.5) | −0.40 (z −0.4) | – |
| WR all | +0.28 (z +0.8) | −0.10 (z −0.3) | +0.34 (z +1.0) | +0.69 (z +1.7) | +0.11 (z +0.3) | – |
| WR top 36 | +0.86 (z +1.0) | +0.19 (z +0.2) | +0.91 (z +1.0) | +2.19 (z +2.4) | −0.38 (z −0.4) | – |
| TE all | −0.09 (z −0.2) | +0.37 (z +0.9) | +0.21 (z +0.5) | −1.02 (z −2.5) | −0.07 (z −0.2) | – |
| TE top 12 | +1.76 (z +1.3) | +0.58 (z +0.5) | −0.13 (z −0.1) | −0.63 (z −0.6) | +0.11 (z +0.1) | – |
| K all | +0.68 (z +1.7) | +0.45 (z +0.9) | −0.06 (z −0.1) | −0.20 (z −0.4) | +0.69 (z +1.4) | – |
| K top 12 | +0.88 (z +1.3) | +0.97 (z +1.1) | −0.39 (z −0.5) | −0.59 (z −0.8) | +1.42 (z +1.8) | – |
| DEF all | −0.88 (z −1.5) | +0.94 (z +1.6) | −1.02 (z −1.7) | −0.14 (z −0.2) | −1.04 (z −1.7) | – |
| DEF top 12 | +1.73 (z +1.4) | +0.74 (z +0.7) | −1.30 (z −1.2) | +0.06 (z +0.1) | −1.37 (z −1.2) | – |

Lead backs are under in all five seasons, most in 2021–22. Nothing else holds a sign.

**Experience** (development, separated from veterans). "Late, against veterans' late" is the group's Week 13–17
level over veterans' in the same weeks, group and phase flags fitted together.

| Group | Weeks 1-4 | Weeks 13-17 | Late, against veterans' late | Weeks 10-17 against 1-9 |
|---|---|---|---|---|
| QB rookie | −2.07 (z −1.0), n 32 | −0.44 (z −0.4), n 107 | −0.12 (z −0.1), n 107 | +0.20 (z +0.2), n 159 |
| QB second year | −2.15 (z −1.4), n 68 | −0.08 (z −0.1), n 108 | +0.74 (z +0.6), n 108 | −0.32 (z −0.3), n 179 |
| QB second year, top 12 | – | +0.21 (z +0.1), n 34 | – | −0.88 (z −0.4), n 58 |
| QB third year | +1.10 (z +0.6), n 51 | +0.01 (z +0.0), n 69 | +0.39 (z +0.3), n 69 | −1.37 (z −1.0), n 118 |
| QB third year, top 12 | −2.91 (z −1.2), n 22 | −1.15 (z −0.5), n 28 | – | −0.63 (z −0.3), n 49 |
| QB veteran (4th year on) | +0.56 (z +0.9), n 429 | −0.22 (z −0.4), n 591 | – | −0.52 (z −1.1), n 987 |
| QB veteran (4th year on), top 12 | +0.57 (z +0.6), n 174 | −0.25 (z −0.3), n 230 | – | −0.67 (z −0.8), n 393 |
| RB rookie | +0.39 (z +0.7), n 133 | +0.17 (z +0.4), n 321 | +0.25 (z +0.7), n 321 | −0.27 (z −0.7), n 503 |
| RB rookie, top 24 | +2.53 (z +1.0), n 20 | −0.60 (z −0.5), n 77 | – | −0.86 (z −0.7), n 121 |
| RB second year | +0.10 (z +0.2), n 220 | +0.36 (z +0.8), n 319 | +0.77 (z +1.8), n 319 | −0.00 (z −0.0), n 529 |
| RB second year, top 24 | −1.55 (z −1.6), n 73 | −1.23 (z −1.1), n 92 | – | +0.54 (z +0.6), n 158 |
| RB third year | −1.06 (z −2.2), n 211 | +0.13 (z +0.3), n 326 | +0.43 (z +1.0), n 326 | +0.56 (z +1.4), n 538 |
| RB third year, top 24 | −2.83 (z −2.7), n 70 | −0.76 (z −0.7), n 95 | – | +1.22 (z +1.3), n 149 |
| RB veteran (4th year on) | +0.29 (z +1.0), n 761 | −0.22 (z −0.9), n 1,076 | – | −0.24 (z −1.1), n 1,820 |
| RB veteran (4th year on), top 24 | +0.03 (z +0.1), n 269 | −1.24 (z −2.2), n 336 | – | −0.68 (z −1.4), n 604 |
| WR rookie | +0.91 (z +1.8), n 241 | +0.86 (z +2.2), n 465 | +0.86 (z +2.5), n 465 | +0.31 (z +0.9), n 785 |
| WR rookie, top 36 | +1.75 (z +1.1), n 35 | +3.45 (z +2.6), n 83 | – | +1.92 (z +1.7), n 141 |
| WR second year | +0.77 (z +1.7), n 348 | +0.42 (z +1.2), n 478 | +0.26 (z +0.8), n 478 | −0.16 (z −0.5), n 828 |
| WR second year, top 36 | −1.00 (z −0.8), n 78 | −0.29 (z −0.3), n 123 | – | −0.04 (z −0.0), n 213 |
| WR third year | −0.19 (z −0.4), n 325 | +0.03 (z +0.1), n 452 | +0.08 (z +0.2), n 452 | +0.17 (z +0.5), n 762 |
| WR third year, top 36 | −0.05 (z −0.1), n 93 | +0.94 (z +1.0), n 136 | – | +0.40 (z +0.5), n 241 |
| WR veteran (4th year on) | +0.17 (z +0.8), n 1,350 | +0.17 (z +0.8), n 1,818 | – | +0.04 (z +0.3), n 3,051 |
| WR veteran (4th year on), top 36 | +0.40 (z +0.8), n 442 | +0.44 (z +0.9), n 558 | – | +0.05 (z +0.1), n 953 |
| TE rookie | −0.52 (z −0.8), n 68 | −0.63 (z −1.3), n 187 | +0.08 (z +0.2), n 187 | −1.32 (z −3.0), n 307 |
| TE rookie, top 12 | – | −0.32 (z −0.2), n 32 | – | −2.05 (z −1.3), n 50 |
| TE second year | −0.54 (z −1.2), n 127 | −0.06 (z −0.1), n 188 | +0.01 (z +0.0), n 188 | −0.17 (z −0.4), n 327 |
| TE second year, top 12 | −0.56 (z −0.4), n 20 | +1.00 (z +0.7), n 31 | – | −1.29 (z −0.9), n 54 |
| TE third year | −0.61 (z −1.2), n 119 | −0.28 (z −0.6), n 190 | −0.15 (z −0.4), n 190 | −0.81 (z −2.1), n 308 |
| TE third year, top 12 | −1.92 (z −1.2), n 24 | −1.20 (z −0.8), n 26 | – | −2.65 (z −2.1), n 42 |
| TE veteran (4th year on) | −0.06 (z −0.2), n 716 | +0.17 (z +0.7), n 872 | – | −0.18 (z −0.9), n 1,491 |
| TE veteran (4th year on), top 12 | +0.18 (z +0.3), n 161 | +0.48 (z +0.7), n 211 | – | −0.14 (z −0.3), n 370 |

- Rookie receivers are above the number early (+0.91) and late (+0.86) against their own Weeks 5–12: closer to "low
  in the middle" than "rising late". The joint fit below puts rookie × late at +0.67 (z 1.6).
- The Base already holds a rookie ramp at WR (`om_b_rook_ramp`) and the matrix a "Rookie, Week 10+" factor.
- Third-year backs early (−1.06, z −2.2) and third-year tight ends in the second half were not registered: no
  mechanism, and the cells either side of them are level.

**Team state** (`team_state` playoff odds before the week, on the row)

| Group | Out of it (odds under 2%) | In (odds over 98%) | Week 18: out | Week 18: in |
|---|---|---|---|---|
| QB all | −0.52 (z −0.7), n 256 | +1.22 (z +1.3), n 169 | – | – |
| QB top 12 | −0.79 (z −0.4), n 21 | +1.84 (z +1.3), n 116 | – | – |
| RB all | +0.26 (z +0.8), n 557 | +0.55 (z +1.4), n 404 | +0.28 (z +0.4), n 180 | +0.19 (z +0.2), n 149 |
| RB top 24 | −0.61 (z −0.7), n 127 | +0.43 (z +0.5), n 141 | +0.32 (z +0.2), n 41 | −3.66 (z −1.8), n 47 |
| WR all | +0.09 (z +0.3), n 876 | +0.04 (z +0.1), n 610 | −0.09 (z −0.1), n 280 | −1.15 (z −1.5), n 233 |
| WR top 36 | +0.59 (z +0.8), n 185 | +0.19 (z +0.2), n 200 | −0.48 (z −0.3), n 68 | −4.48 (z −2.6), n 64 |
| TE all | +0.44 (z +1.3), n 404 | −0.17 (z −0.4), n 252 | −1.38 (z −1.8), n 127 | +0.33 (z +0.4), n 101 |
| TE top 12 | +0.29 (z +0.2), n 68 | −0.56 (z −0.5), n 95 | – | – |
| K all | −0.64 (z −1.5), n 201 | −0.44 (z −1.0), n 139 | – | – |
| K top 12 | −0.53 (z −0.6), n 36 | −0.77 (z −1.3), n 85 | – | – |
| DEF all | −1.15 (z −2.2), n 217 | −0.57 (z −1.0), n 143 | – | – |
| DEF top 12 | −0.26 (z −0.2), n 52 | +0.15 (z +0.2), n 80 | – | – |

**Together** (one regression a position: is it the phase, the player's experience or his team's state?)

| Position | Late | Rookie × late | Second year × late | Out, late | In, late | Rookie × early |
|---|---|---|---|---|---|---|
| QB | −0.47 (z −0.8), n 875 | +0.60 (z +0.4), n 107 | +1.19 (z +0.9), n 108 | −0.84 (z −1.0), n 256 | +1.37 (z +1.5), n 169 | −2.35 (z −1.1), n 32 |
| RB | −0.34 (z −1.4), n 2,042 | +0.30 (z +0.6), n 321 | +0.51 (z +1.0), n 319 | +0.34 (z +1.1), n 557 | +0.57 (z +1.5), n 404 | +0.38 (z +0.6), n 133 |
| WR | +0.13 (z +0.6), n 3,213 | +0.67 (z +1.6), n 465 | +0.09 (z +0.2), n 478 | +0.05 (z +0.2), n 876 | +0.12 (z +0.4), n 610 | +0.70 (z +1.4), n 241 |
| TE | −0.01 (z −0.0), n 1,437 | −0.73 (z −1.5), n 187 | −0.07 (z −0.2), n 188 | +0.44 (z +1.3), n 404 | −0.14 (z −0.3), n 252 | −0.32 (z −0.5), n 68 |

Nothing reaches |z| 2 once the three are fitted together. Player development and team state are both small on top
of the served number; neither hides the other.

## 2. Does a player's own late-minus-early miss repeat?

For each player-season: mean residual late minus mean residual earlier, the position-season mean taken out (that
is section 1's). Then this season's value against his earlier seasons'. r is the reliability, the slope is the
shrinkage weight a model would put on his history; 95% intervals from resampling players (2,000 draws). The cell
named before the run: late 13–18 minus 1–12, on the mean of all earlier seasons, in points.

### late 13-18 minus 1-12

| Position | This season on the season before | This season on the mean of all earlier seasons | Lead players (top third by number), all earlier | As a share of the number, all earlier |
|---|---|---|---|---|
| QB (SD 6.1, 152 player-seasons) | r +0.052 [−0.19, +0.26], z +0.5; slope +0.048 [−0.18, +0.24]; n 78 (37 players) | r +0.028 [−0.26, +0.26], z +0.2; slope +0.032 [−0.31, +0.30]; n 92 (41 players) | r −0.122 [−0.54, +0.32], z −0.5; slope −0.131 [−0.54, +0.37]; n 38 (19 players) | r +0.264 [+0.05, +0.45], z +2.6; slope +0.257 [+0.05, +0.58]; n 92 (41 players) |
| RB (SD 3.9, 402 player-seasons) | r +0.052 [−0.12, +0.23], z +0.6; slope +0.054 [−0.13, +0.23]; n 205 (93 players) | r +0.077 [−0.06, +0.21], z +1.1; slope +0.093 [−0.07, +0.26]; n 223 (101 players) | r +0.018 [−0.18, +0.23], z +0.2; slope +0.024 [−0.26, +0.33]; n 86 (41 players) | r +0.059 [−0.15, +0.26], z +0.6; slope +0.062 [−0.16, +0.26]; n 223 (101 players) |
| WR (SD 3.8, 648 player-seasons) | r −0.053 [−0.18, +0.07], z −0.8; slope −0.051 [−0.17, +0.07]; n 335 (168 players) | r +0.027 [−0.08, +0.12], z +0.5; slope +0.033 [−0.10, +0.15]; n 374 (177 players) | r +0.027 [−0.15, +0.20], z +0.3; slope +0.035 [−0.22, +0.24]; n 148 (64 players) | r +0.003 [−0.12, +0.12], z +0.0; slope +0.003 [−0.17, +0.14]; n 374 (177 players) |
| TE (SD 3.1, 293 player-seasons) | r +0.151 [−0.01, +0.27], z +2.1; slope +0.145 [−0.01, +0.26]; n 153 (68 players) | r +0.089 [−0.07, +0.22], z +1.2; slope +0.103 [−0.08, +0.27]; n 165 (71 players) | r +0.033 [−0.20, +0.21], z +0.3; slope +0.040 [−0.24, +0.27]; n 68 (31 players) | r +0.087 [−0.06, +0.22], z +1.2; slope +0.084 [−0.06, +0.22]; n 165 (71 players) |
| K (SD 2.2, 144 player-seasons) | r +0.142 [−0.08, +0.34], z +1.3; slope +0.142 [−0.08, +0.34]; n 92 (38 players) | r +0.121 [−0.14, +0.31], z +1.0; slope +0.159 [−0.21, +0.36]; n 97 (38 players) | r −0.018 [−0.32, +0.27], z −0.1; slope −0.025 [−0.47, +0.42]; n 38 (24 players) | r +0.097 [−0.15, +0.28], z +0.9; slope +0.124 [−0.22, +0.33]; n 97 (38 players) |
| DEF (SD 3.8, 160 player-seasons) | r −0.012 [−0.18, +0.14], z −0.1; slope −0.012 [−0.18, +0.15]; n 128 (32 players) | r −0.083 [−0.25, +0.08], z −1.0; slope −0.123 [−0.40, +0.11]; n 128 (32 players) | r −0.318 [−0.55, +0.01], z −2.3; slope −0.396 [−0.82, +0.01]; n 46 (24 players) | r −0.015 [−0.18, +0.14], z −0.2; slope −0.022 [−0.29, +0.20]; n 128 (32 players) |

### halves 10-18 minus 1-9

| Position | This season on the season before | This season on the mean of all earlier seasons | Lead players (top third by number), all earlier | As a share of the number, all earlier |
|---|---|---|---|---|
| QB (SD 5.8, 163 player-seasons) | r −0.044 [−0.28, +0.16], z −0.4; slope −0.038 [−0.24, +0.13]; n 84 (36 players) | r +0.015 [−0.21, +0.19], z +0.1; slope +0.017 [−0.25, +0.20]; n 100 (41 players) | r −0.024 [−0.29, +0.19], z −0.2; slope −0.026 [−0.39, +0.19]; n 41 (17 players) | r +0.091 [−0.15, +0.31], z +0.8; slope +0.079 [−0.15, +0.29]; n 100 (41 players) |
| RB (SD 3.8, 446 player-seasons) | r +0.073 [−0.08, +0.20], z +1.0; slope +0.080 [−0.08, +0.23]; n 237 (103 players) | r +0.080 [−0.05, +0.19], z +1.4; slope +0.103 [−0.06, +0.24]; n 262 (114 players) | r +0.085 [−0.07, +0.24], z +1.1; slope +0.125 [−0.11, +0.36]; n 105 (45 players) | r −0.023 [−0.16, +0.11], z −0.3; slope −0.028 [−0.21, +0.12]; n 262 (114 players) |
| WR (SD 3.6, 711 player-seasons) | r +0.038 [−0.08, +0.15], z +0.6; slope +0.041 [−0.08, +0.16]; n 384 (176 players) | r +0.047 [−0.07, +0.16], z +0.8; slope +0.062 [−0.09, +0.20]; n 424 (191 players) | r +0.027 [−0.14, +0.19], z +0.3; slope +0.039 [−0.21, +0.26]; n 168 (70 players) | r −0.017 [−0.13, +0.09], z −0.3; slope −0.023 [−0.17, +0.11]; n 424 (191 players) |
| TE (SD 3.0, 340 player-seasons) | r +0.028 [−0.13, +0.18], z +0.3; slope +0.027 [−0.13, +0.18]; n 187 (78 players) | r +0.087 [−0.06, +0.24], z +1.1; slope +0.113 [−0.08, +0.30]; n 206 (84 players) | r +0.063 [−0.16, +0.28], z +0.6; slope +0.101 [−0.28, +0.43]; n 84 (35 players) | r +0.068 [−0.09, +0.22], z +0.8; slope +0.081 [−0.11, +0.26]; n 206 (84 players) |
| K (SD 2.4, 162 player-seasons) | r +0.075 [−0.17, +0.30], z +0.6; slope +0.084 [−0.19, +0.34]; n 103 (38 players) | r +0.125 [−0.11, +0.31], z +1.2; slope +0.188 [−0.18, +0.48]; n 112 (38 players) | r −0.040 [−0.35, +0.18], z −0.3; slope −0.077 [−0.73, +0.33]; n 45 (25 players) | r +0.140 [−0.09, +0.33], z +1.3; slope +0.192 [−0.13, +0.47]; n 112 (38 players) |
| DEF (SD 3.4, 180 player-seasons) | r −0.030 [−0.20, +0.16], z −0.3; slope −0.029 [−0.20, +0.15]; n 148 (32 players) | r +0.008 [−0.18, +0.21], z +0.1; slope +0.011 [−0.30, +0.26]; n 148 (32 players) | r −0.044 [−0.31, +0.21], z −0.3; slope −0.053 [−0.44, +0.28]; n 51 (25 players) | r +0.056 [−0.12, +0.22], z +0.6; slope +0.068 [−0.18, +0.24]; n 148 (32 players) |

### 13-17 minus 1-4

| Position | This season on the season before | This season on the mean of all earlier seasons | Lead players (top third by number), all earlier | As a share of the number, all earlier |
|---|---|---|---|---|
| QB (SD 7.2, 128 player-seasons) | r −0.019 [−0.30, +0.21], z −0.1; slope −0.016 [−0.26, +0.17]; n 61 (29 players) | r −0.068 [−0.26, +0.09], z −0.8; slope −0.072 [−0.31, +0.09]; n 78 (36 players) | r −0.101 [−0.35, +0.20], z −0.7; slope −0.136 [−0.50, +0.29]; n 30 (13 players) | r +0.077 [−0.17, +0.35], z +0.6; slope +0.073 [−0.19, +0.37]; n 78 (36 players) |
| RB (SD 5.3, 318 player-seasons) | r −0.076 [−0.26, +0.10], z −0.8; slope −0.072 [−0.28, +0.09]; n 148 (77 players) | r −0.061 [−0.18, +0.07], z −1.0; slope −0.065 [−0.23, +0.07]; n 172 (87 players) | r −0.139 [−0.34, +0.07], z −1.3; slope −0.197 [−0.56, +0.10]; n 67 (37 players) | r −0.050 [−0.20, +0.11], z −0.6; slope −0.046 [−0.20, +0.10]; n 172 (87 players) |
| WR (SD 5.2, 532 player-seasons) | r −0.017 [−0.17, +0.13], z −0.2; slope −0.016 [−0.16, +0.13]; n 251 (122 players) | r −0.016 [−0.15, +0.12], z −0.2; slope −0.018 [−0.18, +0.12]; n 290 (138 players) | r +0.087 [−0.12, +0.28], z +0.9; slope +0.104 [−0.14, +0.34]; n 120 (52 players) | r −0.141 [−0.30, +0.03], z −1.7; slope −0.144 [−0.32, +0.03]; n 290 (138 players) |
| TE (SD 4.2, 224 player-seasons) | r +0.195 [−0.06, +0.41], z +1.6; slope +0.200 [−0.06, +0.43]; n 107 (50 players) | r +0.177 [−0.05, +0.38], z +1.6; slope +0.218 [−0.06, +0.48]; n 121 (54 players) | r +0.022 [−0.31, +0.37], z +0.1; slope +0.025 [−0.40, +0.41]; n 51 (26 players) | r +0.241 [+0.02, +0.43], z +2.3; slope +0.289 [+0.03, +0.51]; n 121 (54 players) |
| K (SD 2.9, 136 player-seasons) | r −0.077 [−0.34, +0.18], z −0.6; slope −0.077 [−0.34, +0.18]; n 84 (36 players) | r −0.036 [−0.30, +0.20], z −0.3; slope −0.049 [−0.44, +0.26]; n 91 (37 players) | r −0.001 [−0.35, +0.35], z −0.0; slope −0.001 [−0.67, +0.44]; n 35 (22 players) | r −0.026 [−0.26, +0.20], z −0.2; slope −0.032 [−0.38, +0.25]; n 91 (37 players) |
| DEF (SD 4.7, 160 player-seasons) | r +0.061 [−0.10, +0.21], z +0.8; slope +0.059 [−0.10, +0.20]; n 128 (32 players) | r +0.064 [−0.12, +0.22], z +0.7; slope +0.088 [−0.20, +0.29]; n 128 (32 players) | r +0.023 [−0.36, +0.28], z +0.1; slope +0.026 [−0.51, +0.31]; n 46 (24 players) | r +0.052 [−0.15, +0.20], z +0.6; slope +0.075 [−0.26, +0.28]; n 128 (32 players) |

- **Named cell:** QB +0.03, RB +0.08, WR +0.03, TE +0.09, K +0.12, DEF −0.08; every interval spans zero.
- Of 72 cells, 4 reach |z| 2 (QB as a share of the number, TE season-on-season, TE 13–17 minus 1–4 as a share,
  DEF lead negative); chance gives 3 or 4. No cell holds across the three definitions.
- So no primary was registered for the player effect; three diagnostics were scored to put a number on it.
- **The check** (`check "Chase Brown"`; nothing in code names him): residual by phase 2024 early +8.5, mid +4.2,
  late +3.1; 2025 early −4.9, mid +2.4, late +6.4; 2026 early −2.0, mid −4.1. Late minus earlier: −2.3 then +5.5.
  One late surge, preceded by a season that faded.

## 3. Registered variants (`protocol.Registry`, `protocol.verdict`)

Registered and committed (7067e87) before any was scored; the two Base forms were registered after the served
layers' results and before their own. One primary per idea where section 1 reached |z| 2. Paired on identical
rows, SEs clustered by team-game, seasons pooled with equal weights; the no-change control scores exactly 0 (the
Base walked again differs by 0.0). Targeted rows: the event rows.

- **Served layers:** on event rows, served + d; d = the events' median residual minus the other rows' median
  residual on earlier weeks only, 0 until 100 earlier events. `_prop` multiplies instead (clipped ±0.3).
- **Player's own late effect:** Weeks 13–17 rows of a player with an earlier season's value: served + b × the mean
  of his earlier seasons' late-minus-early; b the slope on seasons before the row's, clipped to 0–0.5.
- **Base input (DEF):** the flag as a Base input, every week refitted.

| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Event rows | Event rows, lead | Weeks 13-17 | Weeks 13-17, lead | Weeks 15-17 | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| rb_lead_late | −0.030% (z −0.72) | 6/6 | +0.00 −0.01 −0.10 −0.05 −0.03 +0.00 | z 0.0 | −0.29% (z −0.71, n 600) | −0.29% (z −0.71, n 600) | −0.12% (z −0.71, n 2042) | −0.29% (z −0.71, n 600) | −0.01% (z −0.06, n 1299) | sound |
| rb_lead_late_prop | −0.050% (z −0.93) | 6/6 | +0.00 +0.00 −0.13 −0.14 −0.05 +0.00 | z 0.0 | −0.47% (z −0.89, n 600) | −0.47% (z −0.89, n 600) | −0.20% (z −0.89, n 2042) | −0.47% (z −0.89, n 600) | −0.13% (z −0.52, n 1299) | diagnostic: sound |
| rb_lead_late_w18 | −0.050% (z −0.73) | 5/6 | +0.05 +0.08 −0.36 −0.08 −0.02 +0.00 | z 0.0 | −0.38% (z −0.7, n 720) | −0.38% (z −0.7, n 720) | −0.26% (z −1.04, n 2042) | −0.61% (z −1.04, n 600) | −0.04% (z −0.15, n 1299) | diagnostic: sound |
| rb_lead12_late | −0.090% (z −1.4) | 5/6 | +0.00 −0.01 +0.05 −0.40 −0.15 +0.00 | z 0.0 | −1.51% (z −1.38, n 300) | −1.51% (z −1.38, n 300) | −0.34% (z −1.38, n 2042) | −0.80% (z −1.38, n 600) | −0.04% (z −0.14, n 1299) | fail |
| wr_rookie_late | +0.000% (z −1.0) | 5/6 | +0.00 +0.00 +0.00 −0.01 +0.00 +0.00 | z 0.0 | −0.05% (z −0.93, n 465) | −0.17% (z −2.37, n 83) | −0.01% (z −0.93, n 3213) | −0.02% (z −2.29, n 900) | −0.01% (z −0.97, n 1993) | sound |
| wr_rookie_h2 | +0.000% (z −0.91) | 6/6 | +0.00 +0.00 +0.00 −0.01 −0.01 +0.00 | z −0.67 | −0.08% (z −0.84, n 785) | −0.21% (z −1.58, n 141) | −0.03% (z −1.58, n 3213) | −0.04% (z −2.17, n 900) | −0.03% (z −1.17, n 1993) | diagnostic: sound |
| wr_rookie_all | −0.010% (z −1.72) | 3/6 | −0.04 +0.02 −0.02 −0.01 −0.01 +0.00 | z −0.1 | −0.09% (z −1.76, n 1582) | −0.14% (z −1.75, n 291) | −0.01% (z −0.46, n 3213) | −0.02% (z −1.26, n 900) | −0.01% (z −0.51, n 1993) | fail |
| te_rookie_h2 | −0.010% (z −0.59) | 5/6 | +0.00 −0.01 +0.07 −0.07 −0.06 −0.01 | z −0.92 | −0.28% (z −0.6, n 307) | −0.62% (z −0.79, n 50) | −0.07% (z −1.03, n 1437) | −0.06% (z −0.57, n 300) | −0.08% (z −0.92, n 889) | sound |
| te_rookie_late | −0.020% (z −1.22) | 5/6 | +0.00 +0.00 +0.03 −0.13 −0.02 +0.00 | z 0.0 | −0.63% (z −1.2, n 187) | −0.53% (z −0.6, n 32) | −0.08% (z −1.21, n 1437) | −0.06% (z −0.61, n 300) | −0.04% (z −0.44, n 889) | fail |
| def_out_late | +0.070% (z 1.24) | 6/6 | +0.00 +0.00 +0.00 +0.02 +0.42 +0.00 | z 0.0 | +0.99% (z 1.23, n 217) | −1.07% (z −0.71, n 52) | +0.27% (z 1.24, n 763) | −0.18% (z −0.72, n 300) | +0.14% (z 0.46, n 477) | sound |
| rb_player_late | −0.060% (z −1.37) | 5/6 | +0.00 +0.00 −0.04 −0.25 −0.07 +0.00 | z 0.0 | −0.42% (z −1.37, n 1060) | −0.31% (z −0.74, n 374) | −0.23% (z −1.37, n 2042) | −0.19% (z −0.74, n 600) | −0.06% (z −0.3, n 1299) | fail |
| wr_player_late | −0.020% (z −1.76) | 5/6 | +0.00 +0.00 −0.07 −0.03 −0.04 +0.00 | z 0.0 | −0.16% (z −1.77, n 1749) | −0.13% (z −1.21, n 636) | −0.09% (z −1.76, n 3213) | −0.09% (z −1.21, n 900) | −0.07% (z −1.11, n 1993) | fail |
| te_player_late | +0.010% (z 0.44) | 6/6 | +0.00 +0.00 +0.00 +0.05 −0.01 +0.00 | z 0.0 | +0.05% (z 0.41, n 748) | +0.13% (z 0.76, n 203) | +0.03% (z 0.41, n 1437) | +0.08% (z 0.76, n 300) | +0.03% (z 0.38, n 889) | diagnostic: sound |
| def_out_late_base | +0.140% (z 0.81) | 5/6 | +0.73 −0.50 −0.12 +0.36 +0.58 −0.30 | z −0.53 | +1.38% (z 0.87, n 217) | −3.05% (z −0.87, n 52) | +0.39% (z 0.86, n 763) | −0.46% (z −0.76, n 300) | +0.05% (z 0.08, n 477) | diagnostic: sound |
| def_elim_late_base | +0.160% (z 0.93) | 5/6 | +0.66 −0.37 −0.02 +0.56 +0.36 −0.28 | z −0.5 | +4.05% (z 2.17, n 189) | −0.54% (z −0.13, n 42) | +0.78% (z 1.74, n 763) | −0.25% (z −0.46, n 300) | +0.36% (z 0.58, n 477) | diagnostic: sound; **wired off** |

| Variant | Role | Verdict |
|---|---|---|
| rb_lead_late | primary | sound path by the letter at −0.03%; lead backs late −0.29%; **not recommended, not wired** |
| rb_lead_late_prop, rb_lead_late_w18, rb_lead12_late | diagnostics | never adoptable; all negative (top 12 fails, z −1.4) |
| wr_rookie_late | primary | sound path by the letter at 0.00%; the step is about 0 (−0.02 to +0.09); lead rookies z −2.4 on 83 rows; **not recommended, not wired** |
| wr_rookie_h2, wr_rookie_all | diagnostics | never adoptable; level, all-season form fails (z −1.7) |
| te_rookie_h2 | primary (cut read off the table) | sound path by the letter at −0.01%; **not recommended, not wired** |
| te_rookie_late | diagnostic | fails (z −1.2) |
| def_out_late | primary | **sound path**, +0.07% (z 1.2), event rows +0.99% (z 1.2); all of it is 2025, the step exists only from 2024 Week 13; a served layer has no live form |
| def_out_late_base, def_elim_late_base | diagnostics | level overall (+0.14%, +0.16%); eliminated rows +4.05% (z 2.2); the second is **wired off** |
| rb_player_late, wr_player_late | diagnostics | fail (z −1.4, −1.8) |
| te_player_late | diagnostic | level (+0.01%, z 0.4) |

- No variant reaches the 2-SE or small-win path. Expected realised gain: 0.00% for every skill primary, +0.01% for
  `def_out_late`.
- 2026 z is 0 for the late forms because no 2026 row moves. The Base forms move 2026 a little through the refit
  (z −0.5), with no eliminated 2026 row graded yet.

**What each does to the level on the rows it moves**

| Variant | Rows moved | Mean residual, before → after | Over the number, before → after | Step, first .. last |
|---|---|---|---|---|
| rb_lead_late | 480 | +0.92 → +1.62 | 49% → 53% | −0.62 .. −0.65 |
| rb_lead_late_prop | 480 | +0.92 → +1.84 | 49% → 54% | −0.08 .. −0.05 |
| rb_lead_late_w18 | 600 | +0.79 → +1.83 | 48% → 54% | −1.19 .. −0.92 |
| rb_lead12_late | 192 | +0.53 → +2.10 | 52% → 57% | −2.33 .. −0.77 |
| wr_rookie_late | 346 | +2.11 → +2.13 | 52% → 53% | −0.02 .. +0.09 |
| wr_rookie_h2 | 667 | +1.89 → +2.00 | 50% → 51% | −0.03 .. −0.07 |
| wr_rookie_all | 1,469 | +1.91 → +1.93 | 51% → 51% | +0.26 .. +0.08 |
| te_rookie_h2 | 194 | +1.07 → +0.77 | 47% → 46% | +0.38 .. +0.03 |
| te_rookie_late | 77 | +0.74 → +0.36 | 45% → 43% | +0.58 .. +0.23 |
| def_out_late | 112 | −0.23 → +0.40 | 42% → 43% | −0.01 .. −1.33 |
| rb_player_late | 811 | +1.34 → +1.37 | 51% → 51% | +0.00 .. +0.09 |
| wr_player_late | 1,352 | +1.57 → +1.56 | 50% → 50% | +0.00 .. +0.03 |
| te_player_late | 407 | +1.31 → +1.33 | 53% → 52% | +0.00 .. +0.10 |

- Lead backs late and rookie receivers late sit at 49% to 53% over the number before any step: the median is
  right. The gap in section 1 is in the mean (the big game), so team totals and odds would see it and accuracy
  does not. The lead-back step pushes them to 53–57% over.

## 4. What is wired

- `scripts/own_model.py`: `ELIM_LATE_POS: tuple = ()` (off), `ELIM_LATE = "elim_late"`,
  `elim_late_features(features, on=None)`; label "Team eliminated, Week 13 on". The field is the matrix's stored
  row field (Week 13+ and `team_state` eliminated), on every history and live row, so no new field, no
  `FIELDS_VERSION` change and no Blend store rebuild (DEF is not a Blend position).
- `tests/test_own_model.py` `ElimLateSwitch` (3 tests, in `board.yml`'s offline list already): off is today's
  input list, fit and prediction exactly, and an eliminated row reads no such factor; on adds the input at the
  named positions only and finds a planted −2 step. Two mutations, both caught (switch turned on: 3 failures; the
  input leaking to another position: 1).
- **An owner decision would turn on:** `ELIM_LATE_POS = ("DEF",)`. It is a diagnostic, so adoption needs it
  registered as a primary and re-scored with 2026 Weeks 13–17 graded (season end). The first build after must be a
  full one (cached fits carry the old input list).
- **Not wired, and what a Blend form would take:** nothing at RB, WR or TE passed with a gain. A week-of-season
  term there would be a derived product in the median-regression member (`blend_model.DERIVED_X`: rookie × Weeks
  13–17, from `om_rookie` and the row's week), with no stored field and no `FIELDS_VERSION` bump; the walk-forward
  files would be refitted under a new input tag (older files are refused), then exports, pushed to `blend-train`
  only after the code is on main. Not worth a training round on a step of about 0.

## 5. Dropped and open

- **Dropped:** a player's own late effect (every position); lead backs late; rookie receivers late; rookie tight
  ends in the second half.
- **Open, season end:** re-run `phase` and `score` once 2026 Weeks 13–17 are graded; register `def_elim_late_base`
  as a primary then if the owner wants it judged.
- **Open, research line:** lead backs beat the median in Weeks 5–12 (53% over) and the mean runs 1.0 high late.
  That is a level question for lead backs by week (with the indoor lift in `reports/research_strong_wind.md`),
  best tried inside the RB stack with the Blend's matrices on the machine.
- **Open:** Week 18 rested starters (lead receivers −4.5 on teams already in). Outside the fantasy season, so it
  matters only to training rows; a "clinched, Week 18" exclusion or flag could be tested.
- **Point in time:** every variant reads only weeks before the row; the player effect only seasons before the
  row's. Playoff odds are `team_state`'s before the week. Section 1 and 2 tables are descriptive (whole sample).
