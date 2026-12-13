# Return points: are they less stable, and do we over-value return men?

Branch `claude/return-points`, 13 Dec 2026. Owner, 8 Dec: "Returning yards as a kick and punt returner isn't something
you can rely on and hence not put someone like that in your lineup." Scripts: `scripts/dev/returnpts/`. Scoring is read
from the cached Sleeper league file (`fs_facts.league_scoring`: 1 point per 15 kick or punt return yards, 6 a return
TD on the day of the run); nothing is hard-coded.

## The answer

**Half right, and the conclusion runs the other way.** Return points are less persistent than scrimmage points:
a returner keeps about 70% of his season return average in his next game against 83% for his scrimmage points, one
in four has no return at all the next game, and three in ten lose half the role over the next four games (one in
eight for a scrimmage role). But we do not over-value return men. The Base model, which has a return input at WR,
is calibrated on them (50% of 40+ yard returners score over its median). The Blend, which serves RB, WR and TE,
**under**-values them: 62% of WR and 61% of RB with 40+ return yards a game score over the served number, and the miss
grows by 0.21 (WR) and 0.26 (RB) points for every return point a game. At the same projection a returner is the
safer player, not the riskier one: he scores under half his number 12 points of chance less often than a
non-returner. Counting return history lighter, as the owner's read implies, loses at both positions (WR −0.94%,
z −12.6; RB −0.63%, z −8.1). A lean toward the Base model on returners gains WR +0.28% (z 5.5, every season,
returners +2.1%): the sound path, not the 2-SE path. It is wired at WR behind a switch that is **off**.

## 1. Persistence (`persistence.py`)

nflverse weekly stats, regular season 2020–26, RB and WR (TEs do not return kicks: 0.08% of TE points). Player-seasons
of 8+ games; "returners" average 1+ return point a game (340 player-seasons), "regulars" 5+ scrimmage points (1,093).
Return points = `model.return_points`; scrimmage points = `model.total_points` minus them.

| Series | Player-seasons | Mean a game | Game SD | SD / mean | Games under half his mean | True SD between players | Games for a mean to be half signal | Lag-1 raw | Lag-1 within his season (SE) | Split-half (SE) | Full-season reliability |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Return points, returners | 340 | 2.72 | 2.76 | 1.02 | 39% | 1.25 | 4.8 | 0.23 | −0.002 (0.019) | 0.58 (0.04) | 0.73 |
| Scrimmage points, the same returners | 340 | 3.73 | 4.31 | 1.16 | 48% | 3.00 | 2.1 | 0.43 | +0.057 (0.023) | 0.81 (0.02) | 0.90 |
| Scrimmage points, regulars | 1,093 | 11.22 | 7.40 | 0.66 | 25% | 4.02 | 3.4 | 0.27 | −0.034 (0.009) | 0.68 (0.02) | 0.81 |
| Return points, every RB/WR | 1,749 | 0.60 | 1.28 | 2.15 | 59% | 1.20 | 1.1 | 0.51 | +0.003 (0.017) | 0.85 (0.01) | 0.92 |
| Scrimmage points, every RB/WR | 1,749 | 8.27 | 6.35 | 0.77 | 34% | 5.25 | 1.5 | 0.44 | −0.030 (0.009) | 0.83 (0.01) | 0.91 |

- Among returners, the return average carries less signal: split-half 0.58 against 0.81 for their own scrimmage
  points; a return average needs 4.8 games to be half signal, a scrimmage average 2.1 (regulars 3.4).
- Neither has spells: within a player's season, one game says nothing about the next (lag-1 within about 0).
- A return game is not wilder than a scrimmage game of the same size: SD / mean 1.02 against 1.16 for the same
  players' scrimmage points. In points, the return part swings by 2.8 a game, the scrimmage part of a regular by 7.4.

**Next game on the history before it** (4+ earlier games this season; slopes, SE by resampling players):

| Rows | n (players) | Return on its season mean | Scrimmage on its season mean | Return on last 4 | Scrimmage on last 4 | Total on the scrimmage mean | Total on the return mean | Return − scrimmage (SE) |
|---|---|---|---|---|---|---|---|---|
| Returners 1+ a game | 3,164 (264) | 0.70 (0.05) | 0.83 (0.04) | 0.58 (0.04) | 0.73 (0.02) | 0.77 (0.04) | 0.70 (0.11) | −0.07 (0.10) |
| Returners 2+ a game | 1,961 (187) | 0.71 (0.06) | 0.84 (0.04) | 0.54 (0.05) | 0.74 (0.03) | 0.77 (0.05) | 0.74 (0.14) | −0.02 (0.15) |
| Returners 3+ a game | 1,173 (129) | 0.77 (0.08) | 0.80 (0.06) | 0.53 (0.08) | 0.68 (0.04) | 0.74 (0.07) | 0.90 (0.18) | +0.16 (0.20) |

A return point of history is worth about 0.70 points next game and a scrimmage point about 0.83: return history
deserves somewhat more shrinkage, about a sixth more. In total points the two weights are not distinguishable
(−0.07, SE 0.10). The fitted models already choose their own weight on it (section 2 tests whether they chose well).

**Role turnover** (share still at half his last-4 level or more, k games played later):

| Role | Rows | 1 game on | 2 | 4 | 8 | The next 4 games as a block | Next season |
|---|---|---|---|---|---|---|---|
| Returner, 20+ yards a game over his last 4 | 2,653 | 58% (any return 76%) | 56% (75%) | 54% (73%) | 52% (70%) | 69% | 58% of 257 (75% of those who played 4+ games) |
| Returner, 40+ yards a game | 1,439 | 59% (any return 83%) | 57% (82%) | 56% (81%) | 54% (78%) | 71% | 64% of 120 (84% of those who played 4+) |
| Scrimmage, 6+ points a game over his last 4 | 9,541 | 72% | 71% | 71% | 69% | 87% | – |
| Scrimmage, 10+ points a game | 5,937 | 73% | 72% | 72% | 70% | 89% | – |

A return role is lost about twice as often as a scrimmage role (31% against 13% over the next four games), and most
of the loss is immediate: it is a switch, not a decay. By season the next-game "any return" share is 69–83% (2024,
the first year of the new kickoff, lowest at 69%; 2026 78%).

## 2. Our error on return men (`errors.py`)

Graded rows 2021–26 of the Blend matrix: the served number (the Blend with its leans, from the training branch's
walk-forward file) and the Base model (the champion column). Buckets by return points a game this season before the
row (last season's where he has no game yet). "Matched" = non-returners in the same projection bin (40 bins), so a
difference belongs to the return role and not to the projection's level. SEs clustered by team-game.

**WR** (13,068 rows)

| Return points a game before the row | Rows | Blend: share over the median (SE) | Median miss | Mean miss vs matched (SE) | MAE vs matched (SE) | Under half the number vs matched | Below floor / above ceiling (matched) | Base: share over | Median miss | MAE vs matched (SE) | Residual SD / matched |
|---|---|---|---|---|---|---|---|---|---|---|---|
| None | 9,404 | 47.4% (0.5) | −0.08 | 0.00 (0.07) | +0.01 (0.05) | −0.1 pts | 4.8% / 10.0% (4.8% / 9.8%) | 45.7% | −0.11 | −0.01 (0.05) | 0.99 |
| Under 1 (under 15 yards) | 1,612 | 51.6% (1.3) | +0.18 | +0.18 (0.15) | −0.09 (0.11) | −6.3 | 4.2% / 9.5% (3.9% / 9.6%) | 49.3% | 0.00 | −0.15 (0.11) | 0.96 |
| 1 to 2.67 (15–40 yards) | 1,015 | 57.8% (1.6) | +0.78 | +0.55 (0.17) | 0.00 (0.13) | −12.8 | 2.9% / 10.0% (2.1% / 9.4%) | 51.7% | +0.08 | −0.25 (0.12) | 0.96 |
| 2.67+ (40+ yards) | 1,022 | **61.8% (1.5)** | **+1.18** | +0.92 (0.17) | −0.14 (0.13) | −12.1 | 2.3% / 10.7% (3.4% / 10.0%) | **49.7%** | −0.04 | **−0.61 (0.12)** | **0.87** |
| Returners 1+, return share of his points 50%+ | 1,145 | 61.7% (1.4) | +0.91 | +0.77 (0.14) | −0.14 (0.11) | −16.6 | 1.9% / 9.1% (1.5% / 9.3%) | 50.7% | +0.05 | −0.59 (0.10) | 0.85 |
| Returners 1+, no return last game | 340 | 52.6% (2.6) | +0.35 | +0.06 (0.30) | −0.08 (0.22) | −5.4 | 3.5% / 9.1% | 45.9% | −0.40 | −0.41 (0.21) | 0.93 |
| Returners 1+, last 4 above season | 844 | 61.7% (1.7) | +1.10 | +0.91 (0.19) | +0.01 (0.14) | −11.8 | 2.1% / 11.7% | 51.9% | +0.14 | −0.38 (0.14) | 0.92 |
| Returners 1+ who are starters (served top 24) | 59 / 98 | 59.3% (6.2) | +3.17 | +0.08 (0.88) | −0.69 (0.51) | +1.0 | 8.5% / 3.4% | 50.0% | 0.00 | −0.64 (0.48) | 0.85 |

Miss on return points a game (season) and on last 4 minus season, points per return point: Blend **+0.205 (SE 0.038)**
and +0.108 (0.102); Base +0.003 (0.039) and +0.070 (0.103).

**RB** (7,717 rows)

| Return points a game before the row | Rows | Blend: share over the median (SE) | Median miss | Mean miss vs matched (SE) | MAE vs matched (SE) | Under half the number vs matched | Below floor / above ceiling (matched) | Base: share over | Median miss | MAE vs matched (SE) | Residual SD / matched |
|---|---|---|---|---|---|---|---|---|---|---|---|
| None | 5,494 | 46.6% (0.6) | −0.03 | +0.06 (0.09) | −0.02 (0.06) | −0.7 pts | 6.9% / 9.3% (7.2% / 9.1%) | 45.5% | −0.09 | −0.02 (0.06) | 1.00 |
| Under 1 | 933 | 52.0% (1.6) | +0.24 | +0.55 (0.19) | +0.19 (0.13) | −4.2 | 5.4% / 11.7% (6.2% / 9.0%) | 49.9% | 0.00 | +0.19 (0.13) | 1.02 |
| 1 to 2.67 | 847 | 54.4% (1.7) | +0.65 | +1.01 (0.20) | +0.40 (0.16) | −8.5 | 3.9% / 11.9% (5.9% / 9.1%) | 52.1% | +0.26 | +0.36 (0.15) | 1.11 |
| 2.67+ (40+ yards) | 438 | **60.5% (2.3)** | **+0.89** | +0.70 (0.24) | +0.03 (0.18) | −12.2 | 4.3% / 10.7% (5.4% / 9.0%) | **54.1%** | +0.47 | −0.13 (0.18) | 0.96 |
| Returners 1+, return share 50%+ | 539 | 56.0% (2.2) | +0.48 | +0.61 (0.19) | +0.14 (0.15) | −10.7 | 2.8% / 12.2% (3.5% / 9.3%) | 50.5% | +0.04 | +0.04 (0.15) | 1.02 |
| Returners 1+, no return last game | 445 | 49.2% (2.4) | −0.01 | +0.39 (0.28) | +0.09 (0.20) | −4.5 | 5.8% / 10.1% | 47.9% | −0.29 | +0.06 (0.19) | 0.99 |
| Returners 1+, last 4 above season | 472 | 57.8% (2.3) | +0.73 | +1.20 (0.29) | +0.38 (0.24) | −10.7 | 4.0% / 11.9% | 51.7% | +0.14 | +0.28 (0.23) | 1.15 |
| Returners 1+ who are starters (served top 12) | 25 / 31 | 40.0% (10.0) | −2.03 | −0.14 (1.60) | −0.82 (1.16) | −4.1 | 4.0% / 8.0% | 45.2% | −2.31 | −0.83 (0.90) | 0.87 |

Miss per return point a game: Blend **+0.262 (0.063)** and +0.286 (0.114); Base +0.174 (0.063) and +0.187 (0.114).

What the tables say:

- **Level.** The Blend is low on returners at both positions, and the more he returns the lower it is. The Base
  model is level at WR (it has `om_ret`) and slightly low at RB (no return input there: 54% over, +0.17 a point,
  z 2.8). Nothing is over-valued.
- **Median against mean.** The same sign: the mean (`mean_pts`, here served + the non-returners' mean miss in the
  bin) is short by +0.9 (WR) and +0.7 (RB) on 40+ yard returners in the Blend; level in the WR Base model.
- **Spread.** A returner is easier to project than a non-returner with the same number: in the calibrated WR Base
  model his residual SD is 0.87 of the matched rows' and his MAE 0.61 lower; he scores under half his number 6 to 17
  points of chance less often. Return yards arrive every week the role is held (a floor), where a depth receiver's
  targets do not. RB spread is level (0.96–1.11).
- **Range.** Floor–ceiling coverage is close to the matched rows'. In the Blend the floor side is a little wide for
  returners and the ceiling a little narrow (WR 40+: 2.3% below, 10.7% above, matched 3.4% / 10.0%), which is the level
  bias again, not a spread error. No range change is suggested.
- **The role just lost.** A returner with no return in his last game is not under-projected (WR Blend 52.6% over,
  Base 45.9%: slightly high). That is the turnover of section 1 showing up, on 340 and 445 rows.
- **Starters.** Returners who rank as starters are 59 WR and 25 RB rows in six seasons: too few to say anything.
  The owner's lineup case (a return man in a starting slot) is rare in the data; the waiver case (which bench
  receiver to hold) is where the bias sits.

## 3. Treatments (`rp_variants.py`, `wired.py`)

Rolling origin 2021–26, identical rows, paired, SE by team-game, seasons pooled equally (`score.compare`); the control
is the base against itself and scores exactly 0 (asserted). A fitted constant for week W comes only from graded rows
of earlier weeks (0 until 400 earlier rows with a return history). Eight forms were named before the run; all are
shown. r = return points a game before the row; t = last 4 minus season. Targeted rows: returners with 20+ return
yards a game (as `reports/league_points_build.md`). A quick check: the rows are the stored matrix, not rebuilt.

**WR, base = the served number** (13,068 rows; 1,746 returners)

| Variant | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners (z) | Returner starters | Top 12 | Top 24 | QB change | Key teammate out | Back from an absence | New team | Player-seasons late gain, over / under (z) | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | 0.00% (0.0) | 6/6 | 0 0 0 0 0 0 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0 / 0 | – | – |
| shrink25: served − 0.25 r (the owner's read) | **−0.94% (−12.6)** | 0/6 | −0.87 −0.70 −0.58 −0.61 −1.55 −1.31 | −1.31% (−4.2) | −7.47% (−14.3) | −2.77% | +0.04% | −0.17% (−2.9) | −1.53% (−4.6) | −1.09% (−6.8) | +0.08% | −2.53% | −0.34 (−5.4) / +0.01 (+2.3) | fail | fail |
| shrink50: served − 0.5 r | −2.33% (−17.2) | 0/6 | −2.09 −1.48 −1.35 −1.42 −3.86 −3.81 | −3.81% (−6.7) | −18.11% (−19.4) | −6.89% | +0.08% | −0.39% (−3.3) | −3.99% (−6.4) | −2.71% (−8.9) | −0.38% | −4.25% | −0.80 (−6.0) / +0.01 (+1.3) | fail | fail |
| add_fit: served + b r, b fitted (0.30–0.35) | +0.25% (2.6) | 6/6 | +0.08 +0.44 +0.26 +0.35 +0.63 −0.25 | −0.25% (−0.7) | +2.31% (3.3) | −2.93% | +0.22% (1.5) | +0.29% (2.2) | −0.19% (−0.4) | +0.53% (2.7) | −0.65% (−2.0) | +2.35% | +0.29 (4.2) / −0.06 (−2.1) | fail | pass |
| add_fit_role: + b r + c t | +0.25% (2.5) | 6/6 | +0.15 +0.41 +0.17 +0.36 +0.65 −0.23 | −0.23% (−0.6) | +2.30% (3.2) | −2.33% (−0.8) | +0.20% | +0.24% (1.8) | −0.14% | +0.49% (2.3) | −0.77% (−2.3) | +0.38% | +0.30 (4.1) / −0.05 (−2.0) | fail | pass |
| lean50: r ≥ 1, halfway to the Base model | +0.27% (4.8) | 6/6 | +0.41 +0.21 +0.17 +0.28 +0.38 +0.19 | +0.19% (1.1) | +2.32% (4.9) | −0.06% | −0.02% | +0.09% (1.3) | +0.15% | +0.33% (2.9) | +0.09% | −0.92% | +0.18 (3.9) / −0.02 (−1.3) | fail | pass |
| lean_ramp: weight 0.5 × clip(r / 2.67) | +0.27% (5.1) | 6/6 | +0.42 +0.23 +0.14 +0.25 +0.36 +0.22 | +0.22% (1.3) | +2.27% (5.1) | +0.46% | −0.03% | +0.08% (1.2) | +0.18% | +0.32% (2.9) | +0.06% | −1.55% (−1.2) | +0.18 (4.0) / −0.02 (−1.6) | fail | pass |
| lean_fit: weight w × clip(r / 2.67), w fitted (0.6–0.7) | +0.20% (3.0) | 6/6 | −0.02 +0.19 +0.15 +0.28 +0.38 +0.21 | +0.21% (0.9) | +1.49% (2.8) | +0.02% | −0.02% | +0.15% | +0.13% | +0.31% (2.2) | −0.04% | −1.93% (−1.2) | +0.20 (3.8) / −0.03 (−1.6) | fail | pass |
| **Wired: the return lean on `om_ret`, on vs off** (`wired.py`) | **+0.28% (5.5)** | 6/6 | +0.41 +0.20 +0.15 +0.23 +0.39 +0.28 | +0.28% (1.8) | **+2.10% (5.1)** | +2.15% (n 74) | −0.02% (−0.2) | +0.09% (1.4) | 0.00% | +0.26% (2.7) | −0.01% | −0.63% (−0.5, n 30) | +0.17 (4.0) / −0.02 (−1.5) | fail (under 0.5%) | **pass** |

Share of 40+ yard returners over the number: served 61.8%; wired lean 56.4%; add_fit 48.4%; shrink25 73.1%.
The wired lean moves 690 rows by more than 0.5 and 259 by more than 1 (largest +3.0 / −1.1; mean +0.06).

**WR, base = the Base model:** shrink25 −0.27% (z −3.6), shrink50 −1.13% (z −8.0); add_fit −0.03% (z −1.9; its
constant ends at 0.00) and add_fit_role −0.06% (z −2.5): nothing to add, the Base model's weight on return history
is already right.

**RB, base = the served number** (7,717 rows; 1,079 returners)

| Variant | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners (z) | Returner starters | Top 12 | QB change | Key teammate out | Back from an absence | New team | Player-seasons late gain, over / under (z) | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | 0.00% (0.0) | 6/6 | 0 0 0 0 0 0 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0 / 0 | – | – |
| shrink25 (the owner's read) | **−0.63% (−8.1)** | 1/6 | −0.20 −0.48 −0.04 −0.37 −1.16 −1.40 | −1.40% (−4.6) | −3.64% (−5.8) | +2.17% (1.1) | +0.02% | −1.47% (−4.7) | −0.86% (−4.9) | −0.31% | +7.33% (1.9) | −0.12 (−3.2) / +0.01 | fail | fail |
| shrink50 | −1.52% (−10.8) | 0/6 | −0.53 −1.12 −0.23 −0.94 −2.67 −3.44 | −3.44% (−6.1) | −9.41% (−8.6) | +3.77% (0.9) | +0.03% | −3.54% (−6.6) | −2.01% (−6.7) | −0.74% | +13.36% (1.7) | −0.26 (−3.4) / +0.02 | fail | fail |
| add_fit: served + b r, b fitted (0.15–0.25) | +0.19% (2.8) | 6/6 | 0.00 +0.03 −0.02 +0.01 +0.41 +0.68 | +0.68% (2.0) | +0.67% (1.5) | −0.70% (−0.5) | 0.00% | +0.43% (1.6) | +0.34% (2.0) | +0.14% | −4.60% (−1.7) | +0.06 (2.7) / −0.03 (−1.7) | fail | pass |
| add_fit_role | +0.09% (1.2) | 5/6 | 0.00 +0.01 −0.18 −0.10 +0.39 +0.39 | +0.39% (1.1) | +0.23% (0.4) | −0.84% | +0.01% | +0.08% | +0.07% | −0.23% | −7.16% (−1.1) | +0.06 (2.1) / −0.02 | fail | pass |
| lean50 | +0.03% (0.7) | 4/6 | +0.07 +0.09 −0.04 −0.12 −0.01 +0.16 | +0.16% (2.1) | +0.28% (0.8) | +0.13% | +0.02% | +0.15% | +0.12% (1.4) | −0.13% | −2.91% (−1.5) | +0.02 (1.5) / −0.02 (−1.7) | fail | pass |
| lean_ramp | +0.04% (1.3) | 5/6 | +0.07 +0.08 −0.03 −0.08 +0.02 +0.17 | +0.17% (2.5) | +0.38% (1.2) | +0.14% | +0.02% | +0.22% (1.8) | +0.13% (1.7) | −0.01% | −2.22% (−1.5) | +0.02 (1.6) / −0.01 (−1.5) | fail | pass |
| lean_fit | +0.02% (1.0) | 5/6 | 0.00 +0.07 −0.03 −0.08 +0.01 +0.14 | +0.14% (2.5) | +0.13% (0.6) | +0.54% | 0.00% | +0.09% | +0.06% | 0.00% | −1.24% (−1.3) | +0.02 (2.2) / −0.01 (−1.6) | fail | pass |

**RB, base = the Base model:** shrink25 −0.43% (z −5.7), shrink50 −1.19% (z −8.5); add_fit +0.03% (z 0.9; constant
0.10 by 2026) and add_fit_role −0.05% (z −1.1): level, as `reports/research_league_points.md` found for a return
input in RB's Base model.

Reading:

- **The owner's direction fails** at both positions and in both models, in every season at WR.
- **WR: the lean toward the Base model passes the sound path** (pooled z 5.5, 2026 z 1.8, returners z 5.1) and
  wins every season. It misses the 2-SE path only on size (0.28% < 0.5%). With eight forms tried, z 5 is not
  selection noise. It closes half the gap (61.8% → 56.4% over) because the weight stops at 0.5; the fitted weight
  (0.6–0.7) and the fitted add (which closes all of it) score no better pooled, and the add loses 2026 (−0.25%) and
  rows back from an absence (z −2.0).
- **RB: the lean is level** (+0.04%), because RB's Base model is short on returners too. The fitted add gains
  +0.19% (z 2.8, 6/6; 2026 +0.68%, z 2.0; returners +0.67%, z 1.5) and passes the sound path on the listed
  criteria, with one flag (new-team rows −4.6%, z −1.7, a small subset). It is a fitted constant, so it belongs in
  the training job, not in a serve-time rule: not wired (below).
- **A role-trend input adds nothing** on top of the level (add_fit_role ≤ add_fit at both positions).

## 4. What is wired (off), and what adoption would need

- `scripts/blend_model.py`: `RET_LEAN_POS = ()` (off), `RET_LEAN_COL = "om_ret"`, `RET_LEAN_FULL = 40/15`,
  `RET_LEAN_W = LEAN_MAX`; `ret_lean_weight(row, pos)`; `lean_weight_for` takes the larger of the line lean, the
  QB-change lean and the return lean. `om_ret` is the Base model's own return points a game (earlier games only).
  Like the QB-change lean it applies to this week's row only. `scripts/blend_live.py`: `ROW_KEEP` keeps `om_ret`, so
  a fast build re-leans the same way. With the switch off, `wired.py` reproduces the served number exactly
  (max difference 0.0) and `tests/test_ret_lean.py` pins "off changes nothing".
- Tests: `tests/test_ret_lean.py` (in `board.yml`'s offline list): off by default; the ramp, the maximum with the
  other leans, missing or bad `om_ret`, this week only, the unleaned guard basis, fast = full; the research helpers'
  point-in-time checks (skipped without numpy).
- **To turn it on:** `RET_LEAN_POS = ("WR",)`. **No store rebuild**: the lean is a serve-time rule on the unleaned
  number and the champion's number, the output guard reads the unleaned number, and the ledger already records
  `lean` and `median_raw`.
- **A full check before adoption** (this was a quick check on stored matrices): (1) rebuild the WR matrix from raw
  data at the current `FIELDS_VERSION` and rerun `wired.py` on it with the training branch's current walk-forward
  file; (2) a live replay of one week with the switch on (`build_board --replay`), confirming a live WR row carries
  `om_ret` into `finish` and that returners move as offline; (3) 12 boards before and after (`scripts/dev/boards.py`).
  A first build after a fast-build cache made before this change reads no `om_ret` from the private copy and leaves
  those rows unleaned until the next full build.
- **Not covered:** next week's and later weeks' numbers (rest of season, where the waiver ranking is made) are not
  leaned, as with the QB-change lean. The return history does not change with the game, so the same lean may hold
  there; it needs its own test on the later-weeks rows (`scripts/research_later_weeks.py`'s harness) before it is
  applied. Given the turnover in section 1 (31% lose half the role within four games), a later-weeks weight should
  be expected to be smaller.

## 5. Tried and dropped

| Idea | Result | Why dropped |
|---|---|---|
| Count return history 25% or 50% lighter (the owner's read) | WR −0.94% / −2.33%, RB −0.63% / −1.52%; Base model −0.27% to −1.19% | Worse everywhere; returners are under-valued, not over-valued |
| A role-trend input (last 4 minus season) beside the level | WR +0.25% (same as without), RB +0.09% (worse than without) | Adds nothing |
| A return add or a role trend in the Base model | WR −0.03% / −0.06%; RB +0.03% / −0.05% | The Base model's weight is already right (WR) or the gain is level (RB) |
| The lean at RB | +0.02% to +0.04% | RB's Base model is short on returners too |
| A fitted lean weight (WR 0.6–0.7) | +0.20%, under the fixed 0.5's +0.27% | No better than the existing constant |
| A fitted add on the served number (WR) | +0.25% (z 2.6) but 2026 −0.25%, back from an absence z −2.0 | The lean is steadier; kept as evidence of the size of the gap |
| A wider or narrower range for returners | Coverage matches the matched rows | The gap is level, not spread |
| Return men as a lineup risk flag | Under half the number 6–17 points of chance less often than matched | The opposite of a risk |

**Open, not built:** RB's fitted add (+0.19%, z 2.8, sound path on the quick check). The clean form is in the
training job: return points a game as an input of RB's median-regression member at a light penalty (as WR's long
view), or a return term in RB's Base model; both change stores or `FIELDS_VERSION`, so they are the chief of staff's
call. `reports/research_league_points.md` already lists the first as the next test.

## 6. Method notes

- Data for sections 2–3: matrices at own-model `FIELDS_VERSION` 15 built 8 Dec (RB, TE: the ranks-back round; WR:
  the WR rank-member round) and the walk-forward files of `origin/blend-train` (13 Dec), read only; rows to 2026
  Week 12. The served number is rebuilt by `scripts/dev/lpts/blend_check.series` (the shipped series, leaned by the
  live functions). No store was rebuilt, written or pushed.
- Return history in sections 2–3 is the feature store's point-in-time window columns (games before the row).
- The mean and the range in section 2 are proxies (the board's mean is the median plus the Base model's mean − median;
  here the non-returners' mean miss in the projection bin stands in for that gap).
- Section 1 is descriptive (all seasons at once); sections 2–3 are point-in-time.
- Rerun: `python3 scripts/dev/returnpts/persistence.py`; with `RP_MAT` (folder of `mat_<POS>.npz`) and `RP_WF`
  (folder of `<POS>.json.gz`): `errors.py POS`, `rp_variants.py POS`, `wired.py WR`.
