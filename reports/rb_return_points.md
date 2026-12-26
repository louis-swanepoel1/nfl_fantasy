# RB return points

Idea `rb_return_points` (registry `reports/registry/rb_return_points_20261226.jsonl`, registered before any score:
one primary, `r3m_ret_rb`, six diagnostics). Research only; nothing here changes a served number. Sections: the verdict,
1 (the frame and the gap as it stands today, task 1), 2 (every registered variant scored, task 2), 3 (the Week 16
replay on the saved board, task 3), 4 (wired state, what would reopen it, open points), then the method.

## Verdict

**In plain words.** Giving RB's expert-rank member the backs' kick and punt return points makes the RB number a
touch more accurate overall (+0.15% of the miss, every season won or tied), but not where it was meant to: the
returners themselves barely move, the gain comes from non-returning backups being read a little lower, and the
top 24, the backs that decide a lineup, get very slightly worse (z -1.08 against a registered floor of -1). So it
is not adopted and **nothing is wired**: no file under `scripts/` outside `scripts/dev/rbret/` changes, no switch,
export or walk-forward file is touched. On this week's board it would have changed nothing at all (section 3).

**NOT ADOPTED. Nothing is wired and no switch was touched.** The registered primary, `r3m_ret_rb` (return points a
game as one more input of RB's weekly-rank member, recipes refitted), passed three of its four registered bars and
missed the fourth by a hair:

| Bar (registered before scoring) | Result | Pass |
|---|---|---|
| (a) `protocol.verdict` (rule season-guard-r3-2026-12-25; subset = returners) | **adopt, small-win path**: miss size +0.15% pooled with the six seasons equal (z +3.8; 0.0067 points, SE 0.0018), won or tied 6 of 6, no season clearly worse, so no guard season | yes |
| (b) pick-right on close pairs, pooled z >= -1 in both views | all RB pairs +0.20 points of rate (z +2.1; 70,958 pairs, 57.3% to 57.5%); top 24 -0.01 (z -0.0; 10,411 pairs, 53.3%) | yes |
| (c) top-24 miss size, pooled z >= -1 | **-0.04% (z -1.08)**: 0.0024 points worse (SE 0.0022) on 2,376 rows; five seasons of six below zero, none beyond z -1.3 | **no** |
| (d) only if the sound path alone passes | not applicable (the small-win path passed). For the record: returners' gain +0.0062 points v the placebo's -0.0001; their share above the number 53.5% to 51.7% | n/a |

- **Path and size.** Small win; expected realised gain +0.022% of RB's error (`protocol`: +0.15% x 0.15). No guard
  season: the worst season is 2022 at -0.01% (z -0.1). 2026 is one season among the six: +0.25% (z +2.6).
- **Why it is right that this did not pass.** The bar it missed is 0.08 of a standard error, so the miss itself is
  noise-sized; I applied it as registered and did not move it. But the gain is also not where the idea said it would
  be. The targeted returners gained +0.15% (z +0.8): inside noise. The gain sits on backups outside the top 24
  (+0.30%, z +4.6), including rows with no return points at all (+0.10%, z +3.9): once the rank member can tell
  returners apart, it also reads everyone else a little lower, which suits non-returning backups (they score above
  the served number only 42.5% of the time). The heaviest returners got worse: 40+ return yards a game, 254 rows,
  -3.4% (z -2.1), every variant with a return term shows the same. The top 24, the rows that decide a lineup, did not
  gain on either loss.
- **The returner gap half closes.** Returners' share above the number: 53.5% to 51.7% (1.33-2.67 band 56.3% to
  53.2%; 2.67+ band 51.6% to 48.0%, now short the other way). The rank member alone goes from 59.2% to 49.4%.
- **The owner's call, if he wants one.** The protocol's own rule says adopt (small win); my registered extra bar (c)
  says no by 0.08 SE. Nothing in `reports/owner_decisions.jsonl` switches RB return points on, so this stays off and
  unwired. If the owner wants the +0.15%, the honest framing is "a small backup-row gain from a better rank member,
  not a returner fix", and it needs a new registration (bar (c) restated before a re-score on later weeks), not a
  re-reading of this one.

## 1. The gap today

**In plain words.** Running backs who return kicks still score above our number more often than not, but the gap is
a little smaller than the gap hunt measured and it is not where the earlier reports implied:

- **Size.** On the number served today, 2,001 returner rows (om_ret >= 0.5, 2021-26) scored above it **53.5%** of the
  time (SE 1.1, z +3.2 against 50%). Their median miss is +0.42 points and their MAE 4.07 (all RB rows: median miss
  0.00, MAE 4.45). Returners are 25% of the RB rows and 23% of the RB error.
- **Against the gap hunt** (54.6%, z 4.1, 1,883 rows): about one point smaller, inside one SE. The same rows served
  the way the earlier frames served them (the rank on every ranked row, no 3-day gate) read 53.7% (z +3.4), so the
  gate is 0.2 of the 1.1 points; the rest is the version-21 frame (the RB share split in the Base model and the
  members, om_ret under today's fields, one more graded week, 118 more returner rows). I could not split that rest
  further without rebuilding the version-19 frame, which this task does not do. The gap survived the share split.
- **Season by season** it is above 50% in five of six: 54.4, 51.5, 48.3, 54.4, 55.0, 54.3% (2021 to 2026); only 2025
  is past 2 SE on its own (z +2.3). 2023 is the one season under 50%.
- **It is a level, not a slope, among returners.** Inside the returner rows the miss does not rise with return points
  (slope -0.08 a return point, SE 0.13). By band: 52.0% at 0.5-1.33, 56.3% (z +3.4) at 1.33-2.67, and back to 51.6%
  (z +0.5, 254 rows) at 2.67+. Over all RB rows the slope is +0.29 (SE 0.08), which is the step between returners and
  everyone else: rows with no return points score above the number only 46.3% of the time (z -5.2).
- **It is a backup story.** 1,680 of the 2,001 returner rows are backups (not their team's highest RB number). They
  score above the number 53.5% of the time; backups who do not return score above it 42.5% (z -8.9). Lead backs
  who return (321 rows) read 53.6%, the same as other lead backs within noise (51.5%). **In the top 24 there is no
  gap**: 241 returner rows, 51.0% (z +0.3).
- **Which member is short: the rank member, clearly.** On the returner rows the weekly-rank member alone (R3m) is
  under the score 59.2% of the time (z +8.5), in every season (53.3 to 61.2%), rising with return points (63.6% at
  1.33-2.67, 67.3% at 2.67+; slope +0.47 a return point, SE 0.13). The Base model is not short on the share
  (51.5%, z +1.3; 48.0% at 2.67+). The rank-free recipe reads 52.8% (z +2.5) and the ranked recipe 54.8% (z +4.4),
  so the rank member carries about two points of the returners' gap into the number, and the lean to the Base model
  takes about one back (53.5% served). This is the same pattern WR showed before its rank member got om_ret, and it
  is what the registered primary targets.
- **What this does and does not say.** The share above the number says the median is short; it does not say MAE will
  fall. Returners' MAE is already the lowest of the bands (they are low-number backups), so the room for a gain in
  miss size is small: that is for task 2 to measure, on the two registered losses.

Miss = points scored minus the number. Mean misses are positive everywhere because the number is a median of a
right-skewed score; compare medians and shares. SEs treat a team-game as one unit. "Lead" = the highest served
number among his team's graded RBs that week. Top 24 = the week's 24 highest served numbers among graded RBs.

### 1.1 The number served today, pooled 2021-26

| Rows | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| All RB rows | 7,967 | 48.3% (0.5) | -3.3 | +0.00 | +1.36 | 4.45 | +0.29 (0.08) |
| No return points (om_ret 0 or below) | 4,478 | 46.3% (0.7) | -5.2 | -0.06 | +1.16 | 4.83 | - |
| om_ret 0 to 0.5 | 1,488 | 47.3% (1.3) | -2.1 | -0.00 | +1.31 | 3.82 | - |
| om_ret 0.5 to 1.33 | 1,042 | 52.0% (1.5) | +1.3 | +0.27 | +1.86 | 4.18 | - |
| om_ret 1.33 to 2.67 | 705 | 56.3% (1.8) | +3.4 | +0.73 | +2.04 | 4.12 | - |
| om_ret 2.67+ (40+ return yards a game) | 254 | 51.6% (3.2) | +0.5 | +0.27 | +1.27 | 3.48 | - |
| **Returners (om_ret >= 0.5)** | 2,001 | 53.5% (1.1) | +3.2 | +0.42 | +1.85 | 4.07 | -0.08 (0.13) |
| Returners, lead back | 321 | 53.6% (2.8) | +1.3 | +0.82 | +2.63 | 6.24 | -0.54 (0.53) |
| Returners, backup | 1,680 | 53.5% (1.2) | +2.9 | +0.40 | +1.70 | 3.65 | +0.03 (0.13) |
| Other rows, lead back | 2,652 | 51.5% (1.0) | +1.6 | +0.33 | +1.53 | 6.41 | +3.68 (1.80) |
| Other rows, backup | 3,314 | 42.5% (0.8) | -8.9 | -0.11 | +0.93 | 3.10 | +1.70 (0.73) |
| Top 24 | 2,376 | 50.5% (1.0) | +0.5 | +0.13 | +1.41 | 6.60 | +0.57 (0.34) |
| Top 24, returners | 241 | 51.0% (3.2) | +0.3 | +0.13 | +2.19 | 6.30 | -0.08 (0.62) |
| Outside the top 24, returners | 1,760 | 53.8% (1.2) | +3.3 | +0.44 | +1.80 | 3.76 | -0.07 (0.13) |
| Fresh rank, returners | 1,728 | 53.8% (1.2) | +3.3 | +0.46 | +1.92 | 4.08 | -0.04 (0.14) |
| No fresh rank, returners | 273 | 51.3% (3.2) | +0.4 | +0.08 | +1.38 | 4.00 | -0.30 (0.34) |

### 1.2 Returners (om_ret >= 0.5), season by season, the number served today

| Season | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| pooled | 2,001 | 53.5% (1.1) | +3.2 | +0.42 | +1.85 | 4.07 | -0.08 (0.13) |
| 2021 | 252 | 54.4% (3.1) | +1.4 | +0.41 | +2.10 | 4.76 | +0.20 (0.69) |
| 2022 | 295 | 51.5% (2.9) | +0.5 | +0.17 | +1.65 | 3.98 | -0.54 (0.39) |
| 2023 | 211 | 48.3% (3.3) | -0.5 | -0.14 | +1.52 | 3.43 | -0.12 (0.48) |
| 2024 | 331 | 54.4% (2.6) | +1.7 | +0.62 | +1.94 | 4.13 | -0.88 (0.32) |
| 2025 | 516 | 55.0% (2.2) | +2.3 | +0.54 | +2.01 | 4.23 | +0.20 (0.26) |
| 2026 | 396 | 54.3% (2.4) | +1.8 | +0.72 | +1.72 | 3.78 | +0.01 (0.18) |

### 1.3 Share above the number (z v 50%), each season: bands, role, top 24 (served today)

| Rows | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| All RB rows | 48.3% (-3.3) | 48.3% (-1.3) | 47.3% (-2.4) | 46.9% (-2.4) | 47.9% (-1.6) | 50.1% (+0.1) | 49.4% (-0.5) |
| No return points (om_ret 0 or below) | 46.3% (-5.2) | 47.6% (-1.5) | 47.8% (-1.4) | 47.3% (-1.6) | 43.9% (-3.4) | 45.5% (-2.5) | 43.8% (-2.8) |
| om_ret 0 to 0.5 | 47.3% (-2.1) | 44.7% (-1.7) | 41.1% (-3.0) | 43.9% (-1.9) | 50.5% (+0.2) | 52.2% (+0.7) | 53.4% (+1.0) |
| om_ret 0.5 to 1.33 | 52.0% (+1.3) | 51.9% (+0.4) | 53.2% (+0.7) | 47.4% (-0.6) | 59.9% (+3.4) | 48.3% (-0.5) | 48.5% (-0.4) |
| om_ret 1.33 to 2.67 | 56.3% (+3.4) | 57.8% (+1.6) | 53.5% (+0.8) | 53.0% (+0.5) | 38.6% (-2.0) | 58.7% (+2.5) | 67.0% (+4.2) |
| om_ret 2.67+ (40+ return yards a game) | 51.6% (+0.5) | 52.4% (+0.2) | 32.0% (-2.0) | 30.0% (-1.3) | 35.7% (-1.1) | 66.7% (+2.9) | 50.0% (+0.0) |
| **Returners (om_ret >= 0.5)** | 53.5% (+3.2) | 54.4% (+1.4) | 51.5% (+0.5) | 48.3% (-0.5) | 54.4% (+1.7) | 55.0% (+2.3) | 54.3% (+1.8) |
| Returners, lead back | 53.6% (+1.3) | 52.6% (+0.3) | 51.6% (+0.2) | 58.7% (+1.2) | 56.4% (+0.9) | 47.8% (-0.4) | 56.6% (+1.0) |
| Returners, backup | 53.5% (+2.9) | 54.7% (+1.4) | 51.5% (+0.5) | 45.5% (-1.1) | 54.0% (+1.3) | 56.1% (+2.6) | 53.9% (+1.5) |
| Other rows, lead back | 51.5% (+1.6) | 54.3% (+1.8) | 50.9% (+0.4) | 53.6% (+1.6) | 49.9% (-0.0) | 49.4% (-0.2) | 50.7% (+0.3) |
| Other rows, backup | 42.5% (-8.9) | 41.6% (-4.4) | 43.1% (-3.9) | 41.8% (-4.2) | 42.5% (-3.6) | 44.9% (-2.2) | 41.6% (-3.3) |
| Top 24 | 50.5% (+0.5) | 52.2% (+0.9) | 49.0% (-0.4) | 51.2% (+0.5) | 52.2% (+0.9) | 48.8% (-0.5) | 49.4% (-0.2) |
| Top 24, returners | 51.0% (+0.3) | 42.1% (-1.0) | 50.0% (+0.0) | 52.9% (+0.3) | 56.8% (+0.8) | 46.8% (-0.4) | 59.5% (+1.2) |
| Outside the top 24, returners | 53.8% (+3.3) | 56.5% (+1.9) | 51.8% (+0.6) | 47.5% (-0.7) | 54.1% (+1.4) | 55.9% (+2.6) | 53.8% (+1.5) |
| Fresh rank, returners | 53.8% (+3.3) | 53.2% (+0.9) | 53.2% (+1.1) | 49.5% (-0.2) | 54.3% (+1.5) | 55.1% (+2.2) | 54.8% (+1.9) |
| No fresh rank, returners | 51.3% (+0.4) | 61.1% (+1.4) | 42.6% (-0.9) | 41.4% (-1.0) | 54.9% (+0.7) | 54.4% (+0.7) | 48.4% (-0.2) |

Rows behind 1.3:

| Rows | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| All RB rows | 7967 | 1370 | 1443 | 1366 | 1339 | 1380 | 1069 |
| No return points (om_ret 0 or below) | 4478 | 863 | 868 | 918 | 709 | 638 | 482 |
| om_ret 0 to 0.5 | 1488 | 255 | 280 | 237 | 299 | 226 | 191 |
| om_ret 0.5 to 1.33 | 1042 | 129 | 126 | 135 | 247 | 236 | 169 |
| om_ret 1.33 to 2.67 | 705 | 102 | 144 | 66 | 70 | 208 | 115 |
| om_ret 2.67+ (40+ return yards a game) | 254 | 21 | 25 | 10 | 14 | 72 | 112 |
| **Returners (om_ret >= 0.5)** | 2001 | 252 | 295 | 211 | 331 | 516 | 396 |
| Returners, lead back | 321 | 38 | 62 | 46 | 55 | 67 | 53 |
| Returners, backup | 1680 | 214 | 233 | 165 | 276 | 449 | 343 |
| Other rows, lead back | 2652 | 473 | 448 | 466 | 457 | 445 | 363 |
| Other rows, backup | 3314 | 645 | 700 | 689 | 551 | 419 | 310 |
| Top 24 | 2376 | 408 | 408 | 408 | 408 | 408 | 336 |
| Top 24, returners | 241 | 38 | 48 | 34 | 37 | 47 | 37 |
| Outside the top 24, returners | 1760 | 214 | 247 | 177 | 294 | 469 | 359 |
| Fresh rank, returners | 1728 | 216 | 248 | 182 | 280 | 437 | 365 |
| No fresh rank, returners | 273 | 36 | 47 | 29 | 51 | 79 | 31 |

### 1.4 MAE, each season (served today)

| Rows | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| All RB rows | 4.45 | 4.76 | 4.34 | 4.11 | 4.35 | 4.66 | 4.48 |
| No return points (om_ret 0 or below) | 4.83 | 5.13 | 4.83 | 4.43 | 4.69 | 5.17 | 4.78 |
| om_ret 0 to 0.5 | 3.82 | 3.52 | 3.18 | 3.45 | 3.79 | 4.22 | 5.16 |
| om_ret 0.5 to 1.33 | 4.18 | 4.89 | 4.40 | 3.53 | 4.53 | 4.01 | 3.69 |
| om_ret 1.33 to 2.67 | 4.12 | 4.04 | 3.81 | 3.54 | 3.22 | 4.74 | 4.35 |
| om_ret 2.67+ (40+ return yards a game) | 3.48 | 7.44 | 2.81 | 1.24 | 1.70 | 3.46 | 3.32 |
| **Returners (om_ret >= 0.5)** | 4.07 | 4.76 | 3.98 | 3.43 | 4.13 | 4.23 | 3.78 |
| Returners, lead back | 6.24 | 6.65 | 5.54 | 6.14 | 7.03 | 6.94 | 5.16 |
| Returners, backup | 3.65 | 4.42 | 3.56 | 2.67 | 3.56 | 3.82 | 3.56 |
| Other rows, lead back | 6.41 | 6.48 | 6.46 | 6.45 | 6.09 | 6.49 | 6.52 |
| Other rows, backup | 3.10 | 3.50 | 3.13 | 2.73 | 3.03 | 3.25 | 2.98 |
| Top 24 | 6.60 | 6.69 | 6.46 | 6.59 | 6.38 | 7.03 | 6.43 |
| Top 24, returners | 6.30 | 6.12 | 5.40 | 6.51 | 7.29 | 7.81 | 4.58 |
| Outside the top 24, returners | 3.76 | 4.52 | 3.70 | 2.83 | 3.74 | 3.87 | 3.70 |
| Fresh rank, returners | 4.08 | 4.54 | 4.07 | 3.44 | 4.24 | 4.20 | 3.86 |
| No fresh rank, returners | 4.00 | 6.08 | 3.47 | 3.34 | 3.55 | 4.38 | 2.79 |

### 1.5 Median miss, each season (served today)

| Rows | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| All RB rows | +0.00 | -0.09 | -0.08 | -0.00 | -0.00 | +0.03 | +0.00 |
| No return points (om_ret 0 or below) | -0.06 | -0.12 | -0.04 | +0.00 | -0.24 | +0.00 | -0.16 |
| om_ret 0 to 0.5 | -0.00 | -0.23 | -0.33 | +0.00 | +0.12 | +0.31 | +0.52 |
| om_ret 0.5 to 1.33 | +0.27 | +0.29 | +0.39 | -0.14 | +1.08 | -0.03 | -0.08 |
| om_ret 1.33 to 2.67 | +0.73 | +0.44 | +0.27 | +0.57 | -0.41 | +1.27 | +1.99 |
| om_ret 2.67+ (40+ return yards a game) | +0.27 | +1.91 | -1.01 | -1.10 | -0.51 | +0.86 | +0.12 |
| **Returners (om_ret >= 0.5)** | +0.42 | +0.41 | +0.17 | -0.14 | +0.62 | +0.54 | +0.72 |
| Returners, lead back | +0.82 | +1.27 | +0.19 | +2.32 | +2.22 | -0.39 | +1.41 |
| Returners, backup | +0.40 | +0.41 | +0.17 | -0.25 | +0.54 | +0.60 | +0.70 |
| Other rows, lead back | +0.33 | +0.76 | +0.14 | +0.62 | -0.00 | -0.15 | +0.13 |
| Other rows, backup | -0.11 | -0.33 | -0.20 | -0.03 | -0.11 | +0.00 | -0.14 |
| Top 24 | +0.13 | +0.43 | -0.08 | +0.37 | +0.75 | -0.19 | -0.02 |
| Top 24, returners | +0.13 | -1.64 | -0.05 | +1.15 | +2.22 | -0.46 | +1.54 |
| Outside the top 24, returners | +0.44 | +0.53 | +0.21 | -0.17 | +0.55 | +0.59 | +0.72 |
| Fresh rank, returners | +0.46 | +0.35 | +0.30 | -0.04 | +0.59 | +0.51 | +0.75 |
| No fresh rank, returners | +0.08 | +2.94 | -0.78 | -0.94 | +0.65 | +0.85 | -0.02 |

### 1.6 Mean miss, each season (served today)

| Rows | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| All RB rows | +1.36 | +1.45 | +1.13 | +1.16 | +1.35 | +1.62 | +1.51 |
| No return points (om_ret 0 or below) | +1.16 | +1.47 | +1.13 | +0.99 | +1.07 | +1.23 | +1.06 |
| om_ret 0 to 0.5 | +1.31 | +0.76 | +0.58 | +1.51 | +1.35 | +1.81 | +2.20 |
| om_ret 0.5 to 1.33 | +1.86 | +2.22 | +1.74 | +1.38 | +2.47 | +1.73 | +1.37 |
| om_ret 1.33 to 2.67 | +2.04 | +1.51 | +1.85 | +2.17 | +0.42 | +2.43 | +2.94 |
| om_ret 2.67+ (40+ return yards a game) | +1.27 | +4.18 | +0.08 | -0.78 | +0.31 | +1.71 | +1.01 |
| **Returners (om_ret >= 0.5)** | +1.85 | +2.10 | +1.65 | +1.52 | +1.94 | +2.01 | +1.72 |
| Returners, lead back | +2.63 | +1.42 | +1.96 | +3.43 | +3.35 | +3.01 | +2.35 |
| Returners, backup | +1.70 | +2.22 | +1.57 | +0.99 | +1.66 | +1.86 | +1.63 |
| Other rows, lead back | +1.53 | +1.93 | +1.13 | +1.49 | +1.52 | +1.34 | +1.81 |
| Other rows, backup | +0.93 | +0.85 | +0.91 | +0.83 | +0.84 | +1.43 | +0.88 |
| Top 24 | +1.41 | +1.43 | +0.92 | +1.27 | +1.79 | +1.57 | +1.50 |
| Top 24, returners | +2.19 | -0.03 | +1.82 | +3.01 | +2.99 | +3.35 | +1.91 |
| Outside the top 24, returners | +1.80 | +2.47 | +1.62 | +1.24 | +1.81 | +1.88 | +1.71 |
| Fresh rank, returners | +1.92 | +1.81 | +1.95 | +1.62 | +2.05 | +2.06 | +1.87 |
| No fresh rank, returners | +1.38 | +3.81 | +0.08 | +0.96 | +1.36 | +1.73 | +0.05 |

### 1.7 Slope of the miss on om_ret (SE by team-game), each season (served today)

| Rows | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| All RB rows | +0.29 (0.08) | +0.42 (0.30) | +0.20 (0.20) | +0.32 (0.26) | +0.24 (0.25) | +0.35 (0.18) | +0.16 (0.14) |
| **Returners (om_ret >= 0.5)** | -0.08 (0.13) | +0.20 (0.69) | -0.54 (0.39) | -0.12 (0.48) | -0.88 (0.32) | +0.20 (0.26) | +0.01 (0.18) |
| Returners, lead back | -0.54 (0.53) | -0.85 (1.43) | -2.07 (1.14) | +1.81 (2.32) | -1.87 (1.43) | +1.98 (1.67) | +0.52 (1.00) |
| Returners, backup | +0.03 (0.13) | +0.68 (0.82) | -0.22 (0.40) | +0.03 (0.48) | -0.69 (0.33) | +0.19 (0.28) | +0.01 (0.18) |
| Top 24 | +0.57 (0.34) | -0.41 (0.56) | +0.21 (0.58) | +2.81 (1.40) | +0.58 (1.17) | +2.38 (1.23) | +0.65 (0.77) |

### 1.8 Which member is short: pooled, each series


Returners (om_ret >= 0.5):

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 2,001 | 53.5% (1.1) | +3.2 | +0.42 | +1.85 | 4.07 | -0.08 (0.13) |
| Served, rank on every ranked row (earlier frames) | 2,001 | 53.7% (1.1) | +3.4 | +0.45 | +1.89 | 4.07 | -0.07 (0.13) |
| Base model | 2,001 | 51.5% (1.1) | +1.3 | +0.21 | +1.64 | 4.09 | -0.14 (0.13) |
| Rank member R3m alone | 1,996 | 59.2% (1.1) | +8.5 | +1.11 | +2.43 | 4.27 | +0.47 (0.13) |
| Rank-free recipe E3 + shift | 2,001 | 52.8% (1.1) | +2.5 | +0.27 | +1.75 | 4.06 | -0.15 (0.13) |
| Ranked recipe R3 + shift | 2,001 | 54.8% (1.1) | +4.4 | +0.53 | +2.00 | 4.07 | -0.03 (0.13) |

No return points (om_ret 0 or below):

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 4,478 | 46.3% (0.7) | -5.2 | -0.06 | +1.16 | 4.83 | - |
| Served, rank on every ranked row (earlier frames) | 4,478 | 46.4% (0.7) | -5.0 | -0.06 | +1.18 | 4.83 | - |
| Base model | 4,478 | 45.8% (0.7) | -5.9 | -0.09 | +1.04 | 4.84 | - |
| Rank member R3m alone | 4,465 | 45.7% (0.7) | -6.1 | -0.22 | +1.10 | 4.96 | - |
| Rank-free recipe E3 + shift | 4,478 | 46.4% (0.7) | -4.9 | -0.03 | +1.19 | 4.85 | - |
| Ranked recipe R3 + shift | 4,478 | 46.9% (0.7) | -4.4 | -0.02 | +1.24 | 4.84 | - |

om_ret 0 to 0.5:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 1,488 | 47.3% (1.3) | -2.1 | -0.00 | +1.31 | 3.82 | - |
| Served, rank on every ranked row (earlier frames) | 1,488 | 47.3% (1.3) | -2.1 | -0.00 | +1.31 | 3.82 | - |
| Base model | 1,488 | 46.4% (1.3) | -2.8 | +0.00 | +1.19 | 3.84 | - |
| Rank member R3m alone | 1,486 | 46.3% (1.3) | -2.9 | -0.15 | +1.10 | 3.91 | - |
| Rank-free recipe E3 + shift | 1,488 | 48.1% (1.3) | -1.4 | +0.00 | +1.33 | 3.84 | - |
| Ranked recipe R3 + shift | 1,488 | 47.4% (1.3) | -2.0 | +0.00 | +1.36 | 3.82 | - |

om_ret 0.5 to 1.33:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 1,042 | 52.0% (1.5) | +1.3 | +0.27 | +1.86 | 4.18 | - |
| Served, rank on every ranked row (earlier frames) | 1,042 | 52.2% (1.5) | +1.5 | +0.29 | +1.89 | 4.17 | - |
| Base model | 1,042 | 51.4% (1.5) | +0.9 | +0.16 | +1.71 | 4.20 | - |
| Rank member R3m alone | 1,038 | 54.1% (1.5) | +2.7 | +0.55 | +2.09 | 4.29 | - |
| Rank-free recipe E3 + shift | 1,042 | 51.9% (1.5) | +1.3 | +0.21 | +1.82 | 4.18 | - |
| Ranked recipe R3 + shift | 1,042 | 52.9% (1.5) | +1.9 | +0.36 | +1.97 | 4.17 | - |

om_ret 1.33 to 2.67:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 705 | 56.3% (1.8) | +3.4 | +0.73 | +2.04 | 4.12 | - |
| Served, rank on every ranked row (earlier frames) | 705 | 56.3% (1.8) | +3.4 | +0.76 | +2.09 | 4.13 | - |
| Base model | 705 | 52.8% (1.8) | +1.5 | +0.43 | +1.77 | 4.13 | - |
| Rank member R3m alone | 704 | 63.6% (1.8) | +7.5 | +1.53 | +2.80 | 4.38 | - |
| Rank-free recipe E3 + shift | 705 | 54.5% (1.8) | +2.4 | +0.60 | +1.90 | 4.10 | - |
| Ranked recipe R3 + shift | 705 | 57.3% (1.8) | +4.0 | +0.90 | +2.23 | 4.14 | - |

om_ret 2.67+ (40+ return yards a game):

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 254 | 51.6% (3.2) | +0.5 | +0.27 | +1.27 | 3.48 | - |
| Served, rank on every ranked row (earlier frames) | 254 | 52.4% (3.2) | +0.7 | +0.30 | +1.32 | 3.48 | - |
| Base model | 254 | 48.0% (3.2) | -0.6 | -0.07 | +0.97 | 3.52 | - |
| Rank member R3m alone | 254 | 67.3% (3.0) | +5.9 | +1.64 | +2.81 | 3.89 | - |
| Rank-free recipe E3 + shift | 254 | 51.6% (3.2) | +0.5 | +0.12 | +1.06 | 3.50 | - |
| Ranked recipe R3 + shift | 254 | 55.5% (3.2) | +1.7 | +0.49 | +1.49 | 3.48 | - |

Returners, lead back:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 321 | 53.6% (2.8) | +1.3 | +0.82 | +2.63 | 6.24 | -0.54 (0.53) |
| Served, rank on every ranked row (earlier frames) | 321 | 54.2% (2.8) | +1.5 | +1.18 | +2.69 | 6.23 | -0.52 (0.53) |
| Base model | 321 | 52.6% (2.8) | +0.9 | +0.51 | +2.35 | 6.22 | -0.75 (0.53) |
| Rank member R3m alone | 321 | 58.3% (2.8) | +3.0 | +1.57 | +3.11 | 6.52 | -0.15 (0.55) |
| Rank-free recipe E3 + shift | 321 | 54.2% (2.8) | +1.5 | +0.89 | +2.68 | 6.24 | -0.54 (0.54) |
| Ranked recipe R3 + shift | 321 | 55.8% (2.8) | +2.1 | +1.22 | +2.84 | 6.25 | -0.41 (0.53) |

Returners, backup:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 1,680 | 53.5% (1.2) | +2.9 | +0.40 | +1.70 | 3.65 | +0.03 (0.13) |
| Served, rank on every ranked row (earlier frames) | 1,680 | 53.6% (1.2) | +3.0 | +0.40 | +1.74 | 3.66 | +0.04 (0.13) |
| Base model | 1,680 | 51.2% (1.2) | +1.0 | +0.15 | +1.50 | 3.68 | -0.02 (0.13) |
| Rank member R3m alone | 1,675 | 59.3% (1.2) | +8.0 | +1.08 | +2.30 | 3.84 | +0.60 (0.13) |
| Rank-free recipe E3 + shift | 1,680 | 52.5% (1.2) | +2.1 | +0.23 | +1.57 | 3.65 | -0.05 (0.13) |
| Ranked recipe R3 + shift | 1,680 | 54.6% (1.2) | +3.8 | +0.52 | +1.84 | 3.66 | +0.07 (0.13) |

Top 24:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 2,376 | 50.5% (1.0) | +0.5 | +0.13 | +1.41 | 6.60 | +0.57 (0.34) |
| Served, rank on every ranked row (earlier frames) | 2,376 | 50.6% (1.0) | +0.6 | +0.13 | +1.43 | 6.60 | +0.60 (0.34) |
| Base model | 2,376 | 49.8% (1.0) | -0.2 | -0.02 | +1.19 | 6.61 | +0.46 (0.34) |
| Rank member R3m alone | 2,370 | 52.1% (1.0) | +2.0 | +0.49 | +1.60 | 6.78 | +0.92 (0.35) |
| Rank-free recipe E3 + shift | 2,376 | 50.6% (1.0) | +0.6 | +0.10 | +1.44 | 6.62 | +0.54 (0.35) |
| Ranked recipe R3 + shift | 2,376 | 51.5% (1.0) | +1.5 | +0.28 | +1.54 | 6.62 | +0.67 (0.34) |

Top 24, returners:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 241 | 51.0% (3.2) | +0.3 | +0.13 | +2.19 | 6.30 | -0.08 (0.62) |
| Served, rank on every ranked row (earlier frames) | 241 | 51.0% (3.2) | +0.3 | +0.13 | +2.25 | 6.29 | -0.05 (0.63) |
| Base model | 241 | 50.2% (3.2) | +0.1 | +0.08 | +1.86 | 6.33 | -0.29 (0.62) |
| Rank member R3m alone | 241 | 56.0% (3.2) | +1.9 | +1.50 | +2.83 | 6.56 | +0.40 (0.64) |
| Rank-free recipe E3 + shift | 241 | 51.0% (3.2) | +0.3 | +0.09 | +2.19 | 6.31 | -0.15 (0.63) |
| Ranked recipe R3 + shift | 241 | 53.1% (3.2) | +1.0 | +0.36 | +2.43 | 6.29 | +0.07 (0.63) |

All RB rows:

| Series | Rows | Above the number (SE) | z v 50% | Median miss | Mean miss | MAE | Slope on om_ret (SE) |
|---|---|---|---|---|---|---|---|
| Served today (control) | 7,967 | 48.3% (0.5) | -3.3 | +0.00 | +1.36 | 4.45 | +0.29 (0.08) |
| Served, rank on every ranked row (earlier frames) | 7,967 | 48.4% (0.5) | -3.1 | +0.00 | +1.38 | 4.45 | +0.31 (0.08) |
| Base model | 7,967 | 47.3% (0.5) | -5.2 | -0.00 | +1.22 | 4.47 | +0.23 (0.08) |
| Rank member R3m alone | 7,947 | 49.2% (0.5) | -1.6 | +0.00 | +1.43 | 4.59 | +0.77 (0.08) |
| Rank-free recipe E3 + shift | 7,967 | 48.3% (0.5) | -3.2 | +0.00 | +1.36 | 4.46 | +0.21 (0.08) |
| Ranked recipe R3 + shift | 7,967 | 49.0% (0.5) | -2.0 | +0.00 | +1.45 | 4.45 | +0.34 (0.08) |

### 1.9 Which member is short: returners' share above the number (z v 50%), each season

| Series | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Served today (control) | 53.5% (+3.2) | 54.4% (+1.4) | 51.5% (+0.5) | 48.3% (-0.5) | 54.4% (+1.7) | 55.0% (+2.3) | 54.3% (+1.8) |
| Served, rank on every ranked row (earlier frames) | 53.7% (+3.4) | 54.0% (+1.3) | 51.5% (+0.5) | 48.8% (-0.4) | 54.7% (+1.8) | 55.2% (+2.4) | 54.8% (+2.0) |
| Base model | 51.5% (+1.3) | 51.6% (+0.5) | 46.8% (-1.1) | 47.4% (-0.8) | 53.5% (+1.3) | 52.5% (+1.1) | 54.0% (+1.7) |
| Rank member R3m alone | 59.2% (+8.5) | 57.9% (+2.6) | 61.2% (+3.9) | 53.3% (+1.0) | 57.9% (+3.0) | 60.5% (+5.1) | 60.9% (+4.5) |
| Rank-free recipe E3 + shift | 52.8% (+2.5) | 52.4% (+0.8) | 49.5% (-0.2) | 48.8% (-0.4) | 53.8% (+1.5) | 54.3% (+1.9) | 54.8% (+2.0) |
| Ranked recipe R3 + shift | 54.8% (+4.4) | 54.4% (+1.4) | 55.3% (+1.8) | 49.3% (-0.2) | 55.9% (+2.3) | 55.8% (+2.6) | 55.3% (+2.2) |

Returners' MAE, each season:

| Series | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Served today (control) | 4.07 | 4.76 | 3.98 | 3.43 | 4.13 | 4.23 | 3.78 |
| Served, rank on every ranked row (earlier frames) | 4.07 | 4.79 | 3.96 | 3.42 | 4.12 | 4.23 | 3.78 |
| Base model | 4.09 | 4.86 | 3.99 | 3.45 | 4.16 | 4.24 | 3.78 |
| Rank member R3m alone | 4.27 | 4.93 | 4.16 | 3.47 | 4.20 | 4.42 | 4.21 |
| Rank-free recipe E3 + shift | 4.06 | 4.78 | 3.96 | 3.45 | 4.13 | 4.22 | 3.76 |
| Ranked recipe R3 + shift | 4.07 | 4.80 | 3.97 | 3.42 | 4.11 | 4.24 | 3.79 |

Returners' slope of the miss on om_ret (SE), each season:

| Series | pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Served today (control) | -0.08 (0.13) | +0.20 (0.69) | -0.54 (0.39) | -0.12 (0.48) | -0.88 (0.32) | +0.20 (0.26) | +0.01 (0.18) |
| Served, rank on every ranked row (earlier frames) | -0.07 (0.13) | +0.24 (0.69) | -0.54 (0.39) | -0.12 (0.48) | -0.83 (0.32) | +0.21 (0.26) | +0.02 (0.18) |
| Base model | -0.14 (0.13) | -0.03 (0.69) | -0.69 (0.39) | -0.24 (0.48) | -1.03 (0.32) | +0.13 (0.26) | -0.00 (0.17) |
| Rank member R3m alone | +0.47 (0.13) | +0.68 (0.69) | -0.30 (0.40) | +0.35 (0.50) | -0.15 (0.35) | +0.64 (0.27) | +0.71 (0.19) |
| Rank-free recipe E3 + shift | -0.15 (0.13) | +0.10 (0.70) | -0.55 (0.39) | -0.22 (0.48) | -0.97 (0.32) | +0.12 (0.26) | -0.06 (0.18) |
| Ranked recipe R3 + shift | -0.03 (0.13) | +0.36 (0.69) | -0.47 (0.39) | -0.06 (0.48) | -0.74 (0.32) | +0.25 (0.26) | +0.03 (0.18) |

## 2. Every registered variant, scored (task 2)

`scripts/dev/rbret/score.py` (`walk base|ret|shuf|zero`, then `report --record`). Frame: section Method (n = 7,967,
returners 2,001, head origin/blend-train ca55a27d5e0a, FIELDS_VERSION 21). The control is the number served today and
scores exactly 0 against itself (asserted, both losses). Gains are against the control; + is better. Miss size = served
MAE against the points scored, paired, SE by team-game, pooled with the six seasons equal (`protocol.pooled`).
Pick-right = pairs of RBs of one week whose control numbers are within 2.0; the difference in the share picked right,
SE by season-week. "Rule alone" is `protocol.verdict` without the registry's primary-only gate (diagnostics can never
adopt). Nothing was tuned, so there is no nested selection.

**The machinery reproduces the published series before anything is added.** The same walk without om_ret
(`rebuilt_no_input`: train_blend.fit_r3m as on main each week, blend_model.score_rank, train_blend.recipes each week,
blend_model.apply_spec) against blend-train's wf/RB.json.gz: R3m 7,947 rows, R3 and E3 7,967 rows. E3: largest
difference 0. R3m and R3: under 1e-6 on every row except **5 rows of 2026 Week 12** (R3m up to 0.108, R3 up to 0.011;
served number up to 0.007; MAE 4.44711 both ways); the cause is not traced (Week 12 is the week Task 1 found held
twice). The recipes read the Base number as `train_blend.Inputs.wf("champ")` does (matrix first) and that reproduces
the stored E3 and R3 on Weeks 13-15 exactly, which answers Task 1's open issue 1.

**The deliberate break changes the result.** The primary's fit with om_ret zeroed on every row when the member is
scored (`break_om_ret_zeroed`): 6,540 rows differ from the primary, the pooled gain falls from +0.0067 to +0.0011
points and the returners' from +0.0062 to -0.0030.

### 2.1 Numbers

| Variant | Role | Served MAE | Miss size: pooled, seasons equal (z) | Won/tied | Pick-right, all RB close pairs (z) | Pick-right, top 24 (z) | Top-24 MAE (z) | Returners (z) | Rows moved 0.5+ | Largest move | Rule alone | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | control | 4.4471 | +0.00% (z +0.0) | 6/6 | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | 0 | +0.00 / +0.00 | adopt (sound) | adopt |
| rebuilt_no_input | check, not registered | 4.4471 | +0.00% (z +1.0) | 6/6 | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00% (z +1.0) | +0.00% (z +1.0) | 0 | +0.00 / -0.01 | adopt (sound) | adopt |
| r3m_ret_rb | PRIMARY | 4.4406 | +0.15% (z +3.8) | 6/6 | +0.20 pts (z +2.1) | -0.01 pts (z -0.0) | -0.04% (z -1.1) | +0.15% (z +0.8) | 188 | +1.46 / -0.85 | adopt (small win) | adopt |
| r3m_ret_w0_rb | diagnostic | 4.4432 | +0.09% (z +2.9) | 6/6 | +0.16 pts (z +2.0) | +0.19 pts (z +1.4) | -0.03% (z -1.0) | +0.11% (z +0.7) | 116 | +1.48 / -0.62 | adopt (small win) | not adopted |
| r3m_ret_plus_add_rb | diagnostic | 4.4402 | +0.16% (z +3.9) | 6/6 | +0.22 pts (z +2.6) | -0.09 pts (z -0.5) | -0.04% (z -1.1) | +0.19% (z +1.0) | 201 | +1.50 / -0.85 | adopt (small win) | not adopted |
| r3m_shuf_rb | diagnostic | 4.4473 | +0.00% (z -0.8) | 4/6 | -0.03 pts (z -1.6) | -0.11 pts (z -1.8) | -0.01% (z -0.9) | +0.00% (z -0.2) | 0 | +0.14 / -0.29 | adopt (sound) | not adopted |
| break_om_ret_zeroed | check, not registered | 4.4459 | +0.02% (z +1.3) | 4/6 | +0.11 pts (z +1.7) | -0.03 pts (z -0.3) | +0.00% (z +0.1) | -0.07% (z -1.3) | 14 | +0.35 / -0.85 | not adopted (None) | not adopted |
| served_add_rb | diagnostic | 4.4448 | +0.06% (z +1.6) | 5/6 | +0.11 pts (z +1.7) | +0.12 pts (z +1.0) | +0.01% (z +0.3) | +0.11% (z +0.8) | 176 | +1.12 / -0.00 | adopt (sound) | not adopted |
| served_add_ls_rb | diagnostic | 4.4450 | +0.06% (z +0.7) | 4/6 | +0.16 pts (z +1.2) | +0.19 pts (z +0.8) | +0.02% (z +0.3) | +0.04% (z +0.1) | 851 | +3.44 / -0.01 | adopt (sound) | not adopted |
| l2_ret_rb | diagnostic | not run | | | | | | | | | | not run |

**Miss size (served MAE gain, % of the control's error; z), season by season**

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled, seasons equal |
|---|---|---|---|---|---|---|---|
| rebuilt_no_input | +0.00% (z +1.8) | -0.00% (z -0.5) | +0.00% (z +1.1) | +0.00% (z +0.2) | +0.00% (z +0.6) | +0.00% (z +1.0) | +0.00% (z +1.0) |
| r3m_ret_rb | +0.33% (z +2.6) | -0.01% (z -0.1) | +0.06% (z +0.8) | +0.03% (z +0.5) | +0.21% (z +2.9) | +0.25% (z +2.6) | +0.15% (z +3.8) |
| r3m_ret_w0_rb | +0.14% (z +1.4) | +0.00% (z +0.0) | +0.01% (z +0.1) | +0.02% (z +0.4) | +0.15% (z +2.2) | +0.23% (z +3.0) | +0.09% (z +2.9) |
| r3m_ret_plus_add_rb | +0.32% (z +2.4) | -0.00% (z -0.0) | +0.07% (z +1.3) | +0.02% (z +0.4) | +0.18% (z +2.9) | +0.36% (z +2.4) | +0.16% (z +3.9) |
| r3m_shuf_rb | +0.01% (z +1.0) | -0.01% (z -0.3) | -0.01% (z -1.3) | -0.00% (z -0.5) | -0.01% (z -2.0) | -0.01% (z -0.9) | +0.00% (z -0.8) |
| break_om_ret_zeroed | +0.22% (z +3.1) | -0.01% (z -0.2) | +0.02% (z +0.5) | +0.02% (z +0.5) | -0.07% (z -2.3) | -0.04% (z -1.5) | +0.02% (z +1.3) |
| served_add_rb | -0.04% (z -1.0) | -0.09% (z -1.2) | -0.03% (z -0.6) | -0.00% (z -0.0) | +0.20% (z +2.3) | +0.32% (z +1.7) | +0.06% (z +1.6) |
| served_add_ls_rb | -0.09% (z -0.3) | -0.17% (z -1.2) | -0.13% (z -1.0) | -0.05% (z -0.4) | +0.33% (z +1.7) | +0.45% (z +1.5) | +0.06% (z +0.7) |

**Returners (om_ret >= 0.5): MAE gain (%; z), season by season**

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled, seasons equal |
|---|---|---|---|---|---|---|---|
| rebuilt_no_input | -0.00% (z -0.5) | +0.00% (z +0.5) | +0.00% (z +0.3) | +0.00% (z +1.2) | +0.00% (z +0.3) | +0.00% (z +1.0) | +0.00% (z +1.0) |
| r3m_ret_rb | +0.22% (z +0.3) | -0.37% (z -0.6) | +0.01% (z +0.0) | -0.14% (z -0.6) | +0.59% (z +2.9) | +0.56% (z +2.1) | +0.15% (z +0.8) |
| r3m_ret_w0_rb | -0.05% (z -0.1) | -0.19% (z -0.4) | +0.03% (z +0.1) | -0.14% (z -0.7) | +0.45% (z +2.4) | +0.60% (z +2.7) | +0.11% (z +0.7) |
| r3m_ret_plus_add_rb | +0.17% (z +0.3) | -0.39% (z -0.8) | +0.14% (z +0.5) | -0.16% (z -1.1) | +0.50% (z +2.9) | +0.88% (z +1.9) | +0.19% (z +1.0) |
| r3m_shuf_rb | +0.01% (z +0.4) | -0.01% (z -0.2) | -0.01% (z -0.5) | -0.02% (z -2.2) | -0.01% (z -1.0) | +0.03% (z +1.1) | +0.00% (z -0.2) |
| break_om_ret_zeroed | -0.11% (z -0.5) | -0.12% (z -0.9) | +0.04% (z +0.3) | +0.05% (z +0.6) | -0.18% (z -2.7) | -0.11% (z -1.5) | -0.07% (z -1.3) |
| served_add_rb | -0.22% (z -1.0) | -0.42% (z -1.0) | -0.14% (z -0.4) | -0.02% (z -0.1) | +0.58% (z +2.2) | +0.95% (z +1.6) | +0.11% (z +0.8) |
| served_add_ls_rb | -0.26% (z -0.2) | -0.75% (z -1.0) | -0.82% (z -0.9) | -0.23% (z -0.5) | +0.92% (z +1.6) | +1.33% (z +1.3) | +0.04% (z +0.1) |

**Top 24: MAE gain (%; z), season by season**

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled, seasons equal |
|---|---|---|---|---|---|---|---|
| rebuilt_no_input | +0.00% (z +1.2) | +0.00% (z +0.3) | +0.00% (z +0.4) | +0.00% (z +0.4) | +0.00% (z +0.8) | +0.00% (z +1.0) | +0.00% (z +1.0) |
| r3m_ret_rb | -0.10% (z -0.6) | -0.12% (z -1.3) | -0.02% (z -0.4) | +0.04% (z +1.0) | -0.01% (z -0.2) | -0.01% (z -0.2) | -0.04% (z -1.1) |
| r3m_ret_w0_rb | -0.16% (z -1.3) | -0.08% (z -1.1) | +0.02% (z +0.4) | +0.01% (z +0.4) | +0.00% (z +0.1) | +0.06% (z +1.7) | -0.03% (z -1.0) |
| r3m_ret_plus_add_rb | -0.10% (z -0.7) | -0.11% (z -1.4) | -0.04% (z -0.9) | +0.03% (z +0.8) | -0.01% (z -0.2) | +0.02% (z +0.2) | -0.04% (z -1.1) |
| r3m_shuf_rb | -0.01% (z -0.7) | +0.02% (z +0.6) | -0.00% (z -0.3) | -0.01% (z -0.6) | -0.01% (z -1.0) | -0.02% (z -1.7) | -0.01% (z -0.9) |
| break_om_ret_zeroed | +0.08% (z +1.4) | -0.07% (z -1.2) | -0.04% (z -0.8) | +0.07% (z +2.0) | -0.02% (z -0.7) | -0.01% (z -0.3) | +0.00% (z +0.1) |
| served_add_rb | -0.04% (z -1.1) | -0.07% (z -1.1) | +0.04% (z +1.2) | +0.02% (z +0.7) | +0.03% (z +0.5) | +0.07% (z +0.8) | +0.01% (z +0.3) |
| served_add_ls_rb | -0.04% (z -0.1) | -0.12% (z -1.0) | +0.10% (z +1.3) | +0.04% (z +0.5) | +0.05% (z +0.5) | +0.09% (z +0.6) | +0.02% (z +0.3) |

**Pick-right, all RB close pairs: points of rate against the control (z), season by season**

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled, seasons equal |
|---|---|---|---|---|---|---|---|
| rebuilt_no_input | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) |
| r3m_ret_rb | +0.53 pts (z +1.7) | +0.05 pts (z +0.2) | +0.13 pts (z +0.5) | -0.27 pts (z -1.4) | +0.43 pts (z +2.9) | +0.31 pts (z +1.5) | +0.20 pts (z +2.1) |
| r3m_ret_w0_rb | +0.28 pts (z +1.4) | +0.15 pts (z +0.7) | +0.16 pts (z +0.6) | -0.19 pts (z -0.9) | +0.29 pts (z +2.5) | +0.28 pts (z +1.7) | +0.16 pts (z +2.0) |
| r3m_ret_plus_add_rb | +0.51 pts (z +1.7) | +0.05 pts (z +0.3) | +0.07 pts (z +0.4) | -0.27 pts (z -1.3) | +0.40 pts (z +2.8) | +0.58 pts (z +2.9) | +0.22 pts (z +2.6) |
| r3m_shuf_rb | -0.04 pts (z -0.9) | -0.05 pts (z -0.8) | -0.03 pts (z -0.6) | +0.06 pts (z +2.9) | -0.04 pts (z -1.1) | -0.10 pts (z -1.3) | -0.03 pts (z -1.6) |
| break_om_ret_zeroed | +0.52 pts (z +1.9) | -0.01 pts (z -0.1) | +0.12 pts (z +1.1) | -0.12 pts (z -0.8) | -0.01 pts (z -0.1) | +0.16 pts (z +1.7) | +0.11 pts (z +1.7) |
| served_add_rb | +0.07 pts (z +1.4) | -0.01 pts (z -0.1) | +0.20 pts (z +1.0) | -0.15 pts (z -0.8) | +0.26 pts (z +2.2) | +0.29 pts (z +1.5) | +0.11 pts (z +1.7) |
| served_add_ls_rb | +0.14 pts (z +0.3) | +0.28 pts (z +1.0) | +0.16 pts (z +0.5) | -0.45 pts (z -1.6) | +0.69 pts (z +3.1) | +0.12 pts (z +0.3) | +0.16 pts (z +1.2) |

**Pick-right, top-24 close pairs: points of rate against the control (z), season by season**

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled, seasons equal |
|---|---|---|---|---|---|---|---|
| rebuilt_no_input | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) |
| r3m_ret_rb | -1.18 pts (z -1.5) | +0.00 pts (z +0.0) | +0.24 pts (z +0.4) | -0.20 pts (z -0.8) | +0.37 pts (z +1.8) | +0.72 pts (z +2.0) | -0.01 pts (z -0.0) |
| r3m_ret_w0_rb | -0.44 pts (z -0.9) | +0.21 pts (z +0.5) | +0.49 pts (z +1.1) | +0.05 pts (z +0.2) | +0.37 pts (z +1.6) | +0.48 pts (z +1.9) | +0.19 pts (z +1.4) |
| r3m_ret_plus_add_rb | -1.31 pts (z -1.7) | -0.11 pts (z -0.2) | -0.05 pts (z -0.1) | -0.25 pts (z -1.1) | +0.43 pts (z +2.3) | +0.72 pts (z +2.0) | -0.09 pts (z -0.5) |
| r3m_shuf_rb | -0.25 pts (z -1.7) | -0.05 pts (z -0.3) | -0.34 pts (z -1.9) | +0.15 pts (z +1.9) | +0.00 pts (z +0.0) | -0.16 pts (z -0.8) | -0.11 pts (z -1.8) |
| break_om_ret_zeroed | -0.19 pts (z -1.0) | +0.21 pts (z +0.8) | -0.10 pts (z -0.4) | +0.00 pts (z +0.0) | +0.00 pts (z +0.0) | -0.08 pts (z -0.4) | -0.03 pts (z -0.3) |
| served_add_rb | -0.12 pts (z -1.5) | -0.11 pts (z -0.3) | +0.39 pts (z +1.1) | +0.00 pts (z +0.0) | +0.25 pts (z +1.3) | +0.32 pts (z +0.7) | +0.12 pts (z +1.0) |
| served_add_ls_rb | -1.25 pts (z -1.4) | +0.26 pts (z +0.5) | +1.22 pts (z +2.0) | +0.00 pts (z +0.0) | +0.74 pts (z +2.1) | +0.16 pts (z +0.2) | +0.19 pts (z +0.8) |

**Control rates and rows**

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Rows | 1370 | 1443 | 1366 | 1339 | 1380 | 1069 |
| Control MAE | 4.760 | 4.335 | 4.107 | 4.349 | 4.662 | 4.475 |
| Close pairs, all RB (control pick-right) | 12297 (56.8%) | 13751 (57.3%) | 12435 (58.0%) | 11665 (57.7%) | 11985 (57.7%) | 8825 (56.5%) |
| Close pairs, top 24 (control pick-right) | 1606 (55.0%) | 1895 (53.2%) | 2052 (52.3%) | 1991 (52.1%) | 1614 (53.4%) | 1253 (53.7%) |

**Views: MAE gain against the number served today, pooled with the seasons equal (z)**

| Rows | n | rebuilt_no_input | r3m_ret_rb | r3m_ret_w0_rb | r3m_ret_plus_add_rb | r3m_shuf_rb | break_om_ret_zeroed | served_add_rb | served_add_ls_rb |
|---|---|---|---|---|---|---|---|---|---|
| All RB rows | 7967 | +0.00% (z +1.0) | +0.15% (z +3.8) | +0.09% (z +2.9) | +0.16% (z +3.9) | +0.00% (z -0.8) | +0.02% (z +1.3) | +0.06% (z +1.6) | +0.06% (z +0.7) |
| Returners (om_ret >= 0.5), the targeted rows | 2001 | +0.00% (z +1.0) | +0.15% (z +0.8) | +0.11% (z +0.7) | +0.19% (z +1.0) | +0.00% (z -0.2) | -0.07% (z -1.3) | +0.11% (z +0.8) | +0.04% (z +0.1) |
| No return points (om_ret 0) | 4478 | +0.00% (z +1.0) | +0.10% (z +3.9) | +0.05% (z +3.3) | +0.10% (z +3.9) | +0.00% (z -0.2) | +0.04% (z +2.0) | +0.00% (z +0.9) | +0.00% (z +0.9) |
| om_ret 0 to 0.5 | 1488 | +0.00% (z +1.0) | +0.19% (z +2.9) | +0.11% (z +3.3) | +0.21% (z +3.2) | -0.02% (z -1.7) | +0.11% (z +2.4) | +0.02% (z +0.6) | -0.03% (z -0.4) |
| om_ret 0.5 to 1.33 | 1042 | +0.00% (z +1.4) | +0.11% (z +0.8) | +0.04% (z +0.4) | +0.05% (z +0.4) | +0.02% (z +1.1) | +0.06% (z +1.0) | +0.03% (z +0.3) | -0.14% (z -0.4) |
| om_ret 1.33 to 2.67 | 705 | +0.00% (z -1.0) | +0.53% (z +1.5) | +0.51% (z +1.7) | +0.68% (z +2.1) | -0.02% (z -0.9) | -0.24% (z -2.2) | +0.51% (z +2.0) | +0.98% (z +1.2) |
| om_ret 2.67+ (40+ return yards a game) | 254 | +0.00% (z +1.0) | -3.40% (z -2.1) | -3.05% (z -2.1) | -2.33% (z -1.6) | -0.01% (z -0.3) | +0.08% (z +0.3) | -2.03% (z -2.0) | -6.85% (z -2.0) |
| Lead back | 2973 | +0.00% (z +1.0) | +0.00% (z +0.1) | -0.02% (z -0.7) | +0.00% (z +0.1) | +0.00% (z -0.8) | +0.01% (z +0.5) | +0.02% (z +0.7) | +0.05% (z +0.7) |
| Backup | 4994 | +0.00% (z +1.0) | +0.32% (z +4.2) | +0.22% (z +3.6) | +0.35% (z +4.2) | +0.00% (z -0.3) | +0.04% (z +1.3) | +0.12% (z +1.5) | +0.08% (z +0.5) |
| Returners, lead back | 321 | +0.00% (z +1.4) | -0.13% (z -0.4) | -0.08% (z -0.3) | -0.14% (z -0.4) | +0.00% (z +0.1) | -0.01% (z -0.1) | +0.05% (z +0.3) | +0.25% (z +0.3) |
| Returners, backup | 1680 | +0.00% (z +1.0) | +0.23% (z +1.0) | +0.17% (z +0.9) | +0.29% (z +1.3) | +0.00% (z -0.4) | -0.10% (z -1.4) | +0.12% (z +0.7) | -0.08% (z -0.2) |
| Top 24 | 2376 | +0.00% (z +1.0) | -0.04% (z -1.1) | -0.03% (z -1.0) | -0.04% (z -1.1) | -0.01% (z -0.9) | +0.00% (z +0.1) | +0.01% (z +0.3) | +0.02% (z +0.3) |
| Top 24, returners | 241 | +0.00% (z +1.1) | -0.37% (z -1.3) | -0.27% (z -1.0) | -0.38% (z -1.3) | +0.02% (z +0.7) | +0.05% (z +0.9) | +0.00% (z +0.0) | +0.05% (z +0.1) |
| Outside the top 24 | 5591 | +0.00% (z +1.0) | +0.30% (z +4.6) | +0.19% (z +3.6) | +0.32% (z +4.5) | +0.00% (z -0.2) | +0.04% (z +1.4) | +0.11% (z +1.6) | +0.10% (z +0.6) |
| Fresh rank | 6920 | +0.00% (z +1.0) | +0.17% (z +3.8) | +0.11% (z +2.9) | +0.18% (z +3.9) | +0.00% (z -0.8) | +0.03% (z +1.3) | +0.08% (z +1.9) | +0.07% (z +0.8) |
| No fresh rank | 1047 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.01% (z +0.2) | +0.00% (z +0.0) | +0.00% (z +0.0) | -0.05% (z -0.4) | -0.06% (z -0.2) |
| Fresh rank, returners | 1728 | +0.00% (z +1.0) | +0.17% (z +0.8) | +0.12% (z +0.7) | +0.20% (z +1.0) | +0.00% (z -0.2) | -0.09% (z -1.3) | +0.18% (z +1.2) | +0.07% (z +0.1) |
| Event: QB change | 840 | +0.00% (z +1.1) | +0.47% (z +3.0) | +0.34% (z +2.9) | +0.44% (z +2.5) | +0.01% (z +0.4) | +0.13% (z +1.8) | +0.25% (z +1.6) | +0.65% (z +1.9) |
| Event: teammate out | 2318 | +0.00% (z +0.7) | +0.18% (z +2.5) | +0.10% (z +1.8) | +0.25% (z +3.1) | +0.00% (z -0.5) | +0.06% (z +1.9) | +0.15% (z +2.1) | +0.21% (z +1.3) |
| Event: back from an absence | 976 | +0.00% (z -1.0) | +0.15% (z +0.8) | +0.14% (z +0.9) | +0.38% (z +1.8) | -0.01% (z -0.4) | +0.24% (z +2.1) | +0.01% (z +0.1) | -0.66% (z -1.5) |
| Event: new team | 415 | +0.00% (z -0.1) | +0.46% (z +2.2) | +0.47% (z +2.8) | +0.45% (z +2.2) | -0.01% (z -0.2) | +0.04% (z +0.4) | +0.22% (z +1.3) | +0.74% (z +1.9) |

**Share of rows scoring above the number**

| Rows | n | control | rebuilt_no_input | r3m_ret_rb | r3m_ret_w0_rb | r3m_ret_plus_add_rb | r3m_shuf_rb | break_om_ret_zeroed | served_add_rb | served_add_ls_rb |
|---|---|---|---|---|---|---|---|---|---|---|
| All RB rows | 7967 | 48.3% | 48.3% | 48.0% | 48.0% | 48.1% | 48.2% | 48.3% | 47.8% | 47.0% |
| Returners (om_ret >= 0.5), the targeted rows | 2001 | 53.5% | 53.5% | 51.7% | 52.0% | 52.3% | 53.5% | 53.7% | 51.7% | 49.0% |
| No return points (om_ret 0) | 4478 | 46.3% | 46.3% | 46.5% | 46.5% | 46.5% | 46.2% | 46.2% | 46.3% | 46.3% |
| om_ret 0 to 0.5 | 1488 | 47.3% | 47.3% | 47.4% | 47.3% | 47.4% | 47.2% | 47.1% | 47.0% | 46.4% |
| om_ret 0.5 to 1.33 | 1042 | 52.0% | 52.0% | 51.5% | 51.7% | 51.7% | 52.0% | 52.0% | 51.2% | 50.0% |
| om_ret 1.33 to 2.67 | 705 | 56.3% | 56.3% | 53.2% | 53.3% | 54.2% | 56.3% | 56.7% | 54.3% | 50.2% |
| om_ret 2.67+ (40+ return yards a game) | 254 | 51.6% | 51.6% | 48.0% | 49.2% | 49.2% | 51.6% | 52.4% | 46.5% | 41.7% |
| Lead back | 2973 | 51.8% | 51.8% | 51.8% | 51.7% | 51.8% | 51.8% | 51.7% | 51.7% | 51.4% |
| Backup | 4994 | 46.2% | 46.2% | 45.8% | 45.8% | 46.0% | 46.2% | 46.3% | 45.5% | 44.3% |
| Returners, lead back | 321 | 53.6% | 53.6% | 52.3% | 52.6% | 53.3% | 53.6% | 53.6% | 53.0% | 50.8% |
| Returners, backup | 1680 | 53.5% | 53.5% | 51.5% | 51.8% | 52.1% | 53.5% | 53.8% | 51.5% | 48.7% |
| Top 24 | 2376 | 50.5% | 50.5% | 50.5% | 50.5% | 50.5% | 50.5% | 50.4% | 50.4% | 50.2% |
| Top 24, returners | 241 | 51.0% | 51.0% | 50.2% | 50.6% | 50.6% | 51.0% | 51.0% | 50.2% | 48.5% |

**Returners' share above the number, season by season**

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| control | 54.4% | 51.5% | 48.3% | 54.4% | 55.0% | 54.3% |
| rebuilt_no_input | 54.4% | 51.5% | 48.3% | 54.4% | 55.0% | 54.3% |
| r3m_ret_rb | 51.2% | 48.1% | 46.9% | 53.5% | 52.7% | 54.3% |
| r3m_ret_w0_rb | 51.6% | 48.8% | 47.4% | 53.5% | 53.1% | 54.3% |
| r3m_ret_plus_add_rb | 51.2% | 50.5% | 47.9% | 54.1% | 53.5% | 53.5% |
| r3m_shuf_rb | 54.4% | 51.5% | 48.3% | 54.4% | 55.0% | 54.3% |
| break_om_ret_zeroed | 54.4% | 52.5% | 48.8% | 54.4% | 55.2% | 54.3% |
| served_add_rb | 53.6% | 49.8% | 47.9% | 53.5% | 51.9% | 52.3% |
| served_add_ls_rb | 47.2% | 46.1% | 46.9% | 52.0% | 49.8% | 50.0% |

**The fitted om_ret coefficient in the rank member (points per return point a game; mean of the weekly fits) and the rank member's stack weight**

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | first fit | latest fit |
|---|---|---|---|---|---|---|---|---|
| om_ret coefficient, primary | +1.281 | +0.913 | +0.898 | +0.766 | +0.792 | +0.977 | +1.059 | +0.949 |
| om_ret coefficient, placebo | -0.120 | -0.161 | +0.024 | +0.003 | +0.024 | +0.091 | +0.122 | -0.002 |
| rank member's mean stack weight, today | 0.271 | 0.378 | 0.277 | 0.262 | 0.231 | 0.143 | | |
| ... with om_ret in the member | 0.336 | 0.436 | 0.330 | 0.299 | 0.290 | 0.219 | | |
| ... placebo | 0.275 | 0.386 | 0.279 | 0.263 | 0.231 | 0.138 | | |

Rank member alone on the returners: base: 59.2% above, MAE 4.270 (all ranked rows 4.591); ret: 49.4% above, MAE 4.149 (all ranked rows 4.545); shuf: 59.2% above, MAE 4.270 (all ranked rows 4.593)

Bars: `{"a_protocol_verdict": {"ok": true, "verdict": "adopt", "path": "small win", "guard": null}, "b_pick_right": {"ok": true, "z_all": 2.13, "z_top24": -0.04}, "c_top24_mae": {"ok": false, "z": -1.08}, "d_sound_only": {"ok": true, "applies": false, "share_control": 0.5347326336831584, "share_variant": 0.5167416291854073}, "pass": false}`

Break (om_ret zeroed at scoring): `{"primary_pooled_gain": 0.0067, "break_pooled_gain": 0.0011, "primary_returners_gain": 0.0062, "break_returners_gain": -0.003, "rows_differ": 6540}`

Parity: `{"R3m": {"rows": 7947, "max_diff": 0.107897528835879, "mean_abs_diff": 2.5992571218340977e-05, "rows_over_1e-6": 5, "one_side_only": 0, "weeks_over_1e-6": ["2026|12"]}, "R3": {"rows": 7967, "max_diff": 0.010526539012185143, "mean_abs_diff": 2.5126350636632163e-06, "rows_over_1e-6": 5, "one_side_only": 0, "weeks_over_1e-6": ["2026|12"]}, "E3": {"rows": 7967, "max_diff": 0.0, "mean_abs_diff": 0.0, "rows_over_1e-6": 0, "one_side_only": 0, "weeks_over_1e-6": []}, "served_rebuilt_v_control": {"max_diff": 0.007368577308529911, "rows_over_1e-6": 5, "mae_rebuilt": 4.4471103264385965, "mae_control": 4.4471104871786675}, "served_from_published_r3_v_control": 0.0, "w0_helper_on_base_member": 0.0}`

### 2.2 Reading the diagnostics

- **r3m_ret_w0_rb** (the new member at today's stack weights and shifts): +0.09% (z +2.9). The recipe refit adds the
  rest (+0.15%): with om_ret inside it the stack trusts the rank member more (mean weight in 2026: 0.14 to 0.22).
- **r3m_shuf_rb** (placebo): 0.00% (z -0.8), coefficient about 0, no row moved 0.5. The effect is om_ret's, not the
  refit's.
- **served_add_rb / served_add_ls_rb** (the cheap adds, registered twice before): +0.06% (z +1.6) and +0.06%
  (z +0.7); both lose 2021-24 and win only 2025-26. The earlier readings (+0.09% z 1.8; +0.10% z 1.0) hold at
  version 21: a level shift, not adoptable on its own.
- **r3m_ret_plus_add_rb**: +0.16% (z +3.9), +0.01 over the primary: nothing material is left for an add once the
  member sees the returns.
- **l2_ret_rb**: not run (call budget; recorded as not run with the reason).
- **The fitted coefficient** is stable: +0.69 to +1.44 points per return point a game across the 96 weekly fits,
  +0.95 at the latest. A return point a game is worth about a point in the rank member; the served number moves
  less (mean move on returners +0.18, 188 rows by 0.5+, 30 by 1+, largest +1.46 / -0.85).

### 2.3 Tried and dropped

| What | Result | Why dropped |
|---|---|---|
| r3m_ret_rb (primary) | +0.15% (z +3.8), 6/6; returners +0.15% (z +0.8); top-24 miss size z -1.08 | registered bar (c) failed; not adopted |
| r3m_ret_w0_rb | +0.09% (z +2.9) | diagnostic; top-24 z -1.01 |
| r3m_ret_plus_add_rb | +0.16% (z +3.9) | diagnostic; top-24 pick-right -0.09 points, top-24 miss size z -1.1 |
| served_add_rb | +0.06% (z +1.6), 5/6 | diagnostic; loses 2021-23 |
| served_add_ls_rb | +0.06% (z +0.7), 4/6 | diagnostic; moves 851 rows for no measurable gain |
| r3m_shuf_rb | 0.00% | placebo |
| l2_ret_rb | not run | call budget |

### 2.4 What a pass would have cost (for a later registration)

- **om_ret into the RB matrix's legacy block** (`dev/bakeoff/data.build`; it is own_model's row field already, so no
  input's definition changes and **FIELDS_VERSION stays 21**), and `blend_model.RANK_RET_POS` gains "RB" (the switch;
  the owner's word).
- **An RB-only training rebuild**: R3m and the recipes (R3, both shifts) for all 96 weeks, about 11 minutes on one
  core; no other member refits. The walk-forward file's input tag changes (`blend_model.input_tag` records the rank
  member's extra), so it is a `blend-train` push the owner approves.
- Kept for a later task, in scratch: the primary's per-row numbers
  (`/tmp/claude-0/s/411218860976/scratchpad/rbret/primary_rows.npz`), its fit trained through 2026 Week 15 and the
  recipes for Week 16 (`/tmp/claude-0/s/411218860976/scratchpad/rbret/primary_latest_fit.json`: om_ret +0.92 points
  per return point a game, fill 0.395, 9,153 rows), the four walks (`walk_base|ret|shuf|zero.npz`) and every number above
  (`score.json`), all under `/tmp/claude-0/s/411218860976/scratchpad/rbret/`.

### 2.5 Registry

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| rb_return_points | r3m_ret_rb | primary | PRIMARY. The route WR took (reports/research_return_blend.md; blend_model.RANK_RET_POS, on at WR since 16 Dec): RB's rank member R3m gains ONE input, om_ret, fitted exactly as train_blend.fit_r3m fits it today (same LAD-ridge, lambda 3, same rows and ramp weights, RB's om_rb_esh term kept), refitted every week walk-forward; a row with no om_ret reads the training fill as fit_r3m's Prep does. Then RB's recipes are refitted every week on the rebuilt R3m history with train_blend.recipes (stack weights, both shifts), and the number is served as today (same leans). No other member is refitted (L2, L3, H1/H5, A4, M1 and the champion keep their published walk-forward numbers). Against the CONTROL. Chosen over the served add because the add was registered twice and is a level shift (+0.09% z 1.8 with returners +0.02%, reports/research_return_blend.md; +0.10% z 1.0, reports/research_gap_hunt.md) while the same input in WR's rank member gained +0.30% (z 5.0, 6 of 6, returners +1.11%); cost: an RB-only training rebuild (R3m and recipes) and om_ret added to the RB matrix. PASS needs all of: (a) protocol.verdict on loss 1 (per-season paired MAE, subset = the targeted returners, sound = the statement below) says adopt or adopt with guard; (b) pick-right on close pairs is not harmed: pooled z >= -1 in both views; (c) top-24 MAE pooled z >= -1; (d) if only the sound path passes, the gain on the targeted returners is above the placebo's (r3m_shuf_rb) and their share above the number moves toward 50%. Anything else: NOT ADOPTED, nothing wired. A pass comes back wired OFF; the switch is the owner's. SOUND: Kick and punt return yards score in this league (1 point per 15 yards) and no input of RB's Blend sees them: the weekly expert rank ignores returns and RB's Base model has no return input, so backs who return kicks score above our number 54.6% of the time (z 4.1, 1,883 rows). FRAME (every variant, identical rows): graded RB rows 2021-26 of the RB Blend matrix at own_model FIELDS_VERSION 21 (after the RB share split), through the latest graded 2026 week on origin/blend-train's head; the worker states n and the head. CONTROL = the RB number served today, rebuilt as blend_model serves it on main (the ranked recipe R3 where the weekly rank is fresh, else the rank-free E3, each with its walk-forward median shift, then every lean blend_model.lean_weight_for applies on main), from blend-train's published wf/RB.json.gz; it must reproduce the published series (largest difference reported) and scores exactly 0 against itself (asserted). om_ret = own_model's row field at RB (kick and punt return points a game on the league's scoring, earlier games only, point-in-time), joined by season/week/player; it is not an RB matrix or legacy column today. LOSSES, both led with: (1) miss size: served MAE against the fantasy points actually scored, paired row by row, SE clustered by team-game, each season 2021-26 and pooled with the six seasons equal (2026 one season among them); (2) pick-right on close RB pairs: two RBs of the same season-week whose CONTROL numbers are within 2.0 points; right = the one the variant ranks higher scored more (a tie in either counts half); two views: all graded RB rows, and both among the week's top 24 by the control number; paired difference against the control, SE clustered by season-week, each season and pooled. TARGETED ROWS (named before scoring): returners = om_ret >= 0.5 (the 1,883-row cell of reports/research_gap_hunt.md). Also reported, never a bar: bands of om_ret (0; 0-0.5; 0.5-1.33; 1.33-2.67; 2.67+ = 40+ return yards a game), role (lead = the highest control number among his team's RBs that week; backup = the rest), top 24, fresh rank against no fresh rank, own_views event subsets, the share of rows scoring above the number per band, rows moved by 0.5+ and the largest move. RULE: scripts/protocol.py on main, RULE season-guard-r3-2026-12-25 (owner 24-25 Dec 2026: 2026 is one season, a single season clearly worse, z < -2, adopts with a guard; two block). Nothing is tuned: no grid, so no nested selection; every constant below is fixed here. | 2026-12-26T20:18:06 | n 7967; served MAE 4.4471 -> 4.4406; pooled +0.15% (z +3.8), won/tied 6/6; seasons % +0.33, -0.01, +0.06, +0.03, +0.21, +0.25; returners +0.15% (z +0.8) n 2001; pick-right all +0.20 pts (z +2.1) pairs 70958, top 24 -0.01 pts (z -0.0) pairs 10411; top-24 MAE -0.04% (z -1.1); rule alone: adopt (small win); verdict: adopt; bars a/b/c/d True/True/False/True -> NOT ADOPTED |
| rb_return_points | r3m_ret_w0_rb | diagnostic | Diagnostic. The primary's rebuilt R3m at TODAY's published stack weights and shifts (no recipe refit): the member change without the re-weighting. | 2026-12-26T20:18:06 | n 7967; served MAE 4.4471 -> 4.4432; pooled +0.09% (z +2.9), won/tied 6/6; seasons % +0.14, +0.00, +0.01, +0.02, +0.15, +0.23; returners +0.11% (z +0.7) n 2001; pick-right all +0.16 pts (z +2.0) pairs 70958, top 24 +0.19 pts (z +1.4) pairs 10411; top-24 MAE -0.03% (z -1.0); rule alone: adopt (small win); verdict: not adopted |
| rb_return_points | r3m_shuf_rb | diagnostic | Diagnostic, placebo. The primary with om_ret shuffled across the RB rows of each season-week (numpy seed 0) before the fit and the scoring; recipes refitted the same way. A real return effect must beat it on the returners. | 2026-12-26T20:18:06 | n 7967; served MAE 4.4471 -> 4.4473; pooled +0.00% (z -0.8), won/tied 4/6; seasons % +0.01, -0.01, -0.01, -0.00, -0.01, -0.01; returners +0.00% (z -0.2) n 2001; pick-right all -0.03 pts (z -1.6) pairs 70958, top 24 -0.11 pts (z -1.8) pairs 10411; top-24 MAE -0.01% (z -0.9); rule alone: adopt (sound); verdict: not adopted |
| rb_return_points | served_add_rb | diagnostic | Secondary (the cheap route, no training rebuild). Today's unleaned served number + b x om_ret, b = the walk-forward LAD slope of the number's miss on om_ret over earlier rows with a return history (0 until 400 such rows), then the leans as today: rb_ret_add of reports/registry/return_blend.jsonl re-scored at FIELDS_VERSION 21. | 2026-12-26T20:18:06 | n 7967; served MAE 4.4471 -> 4.4448; pooled +0.06% (z +1.6), won/tied 5/6; seasons % -0.04, -0.09, -0.03, -0.00, +0.20, +0.32; returners +0.11% (z +0.8) n 2001; pick-right all +0.11 pts (z +1.7) pairs 70958, top 24 +0.12 pts (z +1.0) pairs 10411; top-24 MAE +0.01% (z +0.3); rule alone: adopt (sound); verdict: not adopted |
| rb_return_points | served_add_ls_rb | diagnostic | Secondary. research_gap_hunt.py's rb_return_add as registered there: served + g x om_ret, g = the least-squares slope of the miss on om_ret over earlier rows (200+), clipped to [0, 1]; re-scored on this frame. | 2026-12-26T20:18:06 | n 7967; served MAE 4.4471 -> 4.4450; pooled +0.06% (z +0.7), won/tied 4/6; seasons % -0.09, -0.17, -0.13, -0.05, +0.33, +0.45; returners +0.04% (z +0.1) n 2001; pick-right all +0.16 pts (z +1.2) pairs 70958, top 24 +0.19 pts (z +0.8) pairs 10411; top-24 MAE +0.02% (z +0.3); rule alone: adopt (sound); verdict: not adopted |
| rb_return_points | l2_ret_rb | diagnostic | Secondary (the median-regression route; run only if the call budget allows, else recorded as not run). om_ret as one more column of RB's L2 member at the light penalty 0.01 (scripts/dev/rainx/rainx.py walk), L2 refitted at Weeks 2, 6, 10, 14 of each season with its frozen penalties, A4 and the recipes refitted on it as scripts/dev/blendrb/rebuild_rb.py does; R3m unchanged. | 2026-12-26T20:18:06 | not run: call budget: needs a 4-weekly L2 control walk and an L2+om_ret walk (24 fits each on the full RB matrix), A4 and the recipes refitted on both; the primary and five diagnostics took the budget |
| rb_return_points | r3m_ret_plus_add_rb | diagnostic | Diagnostic. The primary plus served_add_rb's fitted add on the primary's own unleaned number: is anything left after the member sees the returns? | 2026-12-26T20:18:06 | n 7967; served MAE 4.4471 -> 4.4402; pooled +0.16% (z +3.9), won/tied 6/6; seasons % +0.32, -0.00, +0.07, +0.02, +0.18, +0.36; returners +0.19% (z +1.0) n 2001; pick-right all +0.22 pts (z +2.6) pairs 70958, top 24 -0.09 pts (z -0.5) pairs 10411; top-24 MAE -0.04% (z -1.1); rule alone: adopt (small win); verdict: not adopted |

## 3. Week 16 replay on the saved board (task 3)

**In plain words.** On the board the owner has for Week 16 the primary moves **no number at all**: every RB is served
by the rank-free recipe this week, and that recipe is the same with or without the primary. Even in a what-if where
last week's expert rank is treated as fresh, the moves are a few tenths of a point and change no lineup, close call
or waiver order.

- **Board.** The owner's saved board (`.cache/boards/11.json`, built Thu 24 Dec 17:28 SAST) and that build's saved
  blend state (`.cache/blend_live_2026_16.json`: each RB's member numbers and split and lean columns, export
  `4e665094`). No network; no board was built, so nothing needed reverting. `scripts/dev/rbret/replay.py`; numbers in
  `/tmp/claude-0/s/411218860976/scratchpad/rbret/replay.json`.
- **Arms.** Control: blend-train's head RB export (`models/blend_RB/`, ca55a27d) as published. Primary: the same
  export with R3m and the recipes replaced by Task 2's fit through 2026 Week 15 for Week 16 (om_ret +0.92 points a
  return point a game before clipping, fill 0.395). Both scored through `blend_live.finish`, the live scorer. The
  control reproduces the board's healthy number for the owner's starting RB (Etienne Jr. 13.38 v 13.4 on the board);
  Chase Brown reads 17.46 v the board's 16.4 (the board's export is two days older and his number there carries the
  build's in-doubt reading), so the table below compares the two arms with each other, never with the board.
- **om_ret at Week 16.** Recomputed from own_model's history (games through Week 15 only, own_model's own rule); the
  same code reproduces the Week 15 rows' om_ret exactly (127 rows, largest difference 0.0). 48 of the 126 RBs in the
  build are returners (om_ret >= 0.5).
- **Why nothing moves as served.** The latest weekly RB rank scrape is dated Fri 18 Dec; every Week 16 game is on
  24 Dec or later, more than 3 days on, so `own_model.rank_fresh` counts it stale and all 126 RB rows take the
  rank-free recipe E3 (0 ranked rows). The primary changes only R3m and the ranked recipe; its rank-free recipe is
  identical to the published one, field by field (same stack weights, same shift -0.0948). Largest move as served: **0.00**.
- **What-if: the Dec 18 scrape counted as fresh** (120 of 126 rows ranked; never served, shown only to size the
  idea). Returners +0.004 on average, other backs -0.075; largest move 0.57 (Achane, no return points, down);
  10 rows move 0.25+, 1 row 0.5+.

Top RB returners by om_ret this week, and the owner's two RBs ("not mine" = not on the owner's roster; the saved
board does not carry every team's roster, so rostered-elsewhere and free agent are not told apart, except a player on
the board's trade chart, shown with his team):

| RB | Team | om_ret | Who has him | Served today (E3) | With the primary | Move | Fresh-rank reading: today (R3) | With the primary | Move |
|---|---|---|---|---|---|---|---|---|---|
| Dylan Laube | LV | 5.02 | not mine | 4.51 | 4.51 | +0.00 | 4.34 | 4.50 | +0.16 |
| Kene Nwangwu | NYJ | 4.51 | not mine | 3.45 | 3.45 | +0.00 | 3.29 | 3.47 | +0.18 |
| Khalil Herbert | ATL | 4.48 | not mine | 5.76 | 5.76 | +0.00 | 5.42 | 5.66 | +0.24 |
| Seth McGowan | IND | 4.34 | not mine | 7.74 | 7.74 | +0.00 | 7.26 | 7.40 | +0.14 |
| Jaylen Wright | MIA | 4.01 | not mine | 6.98 | 6.98 | +0.00 | 6.90 | 7.23 | +0.33 |
| Trevor Etienne | CAR | 4.00 | not mine | 4.72 | 4.72 | +0.00 | 4.53 | 4.51 | -0.01 |
| Jaydon Blue | NO | 3.76 | not mine | 6.26 | 6.26 | +0.00 | 5.68 | 5.83 | +0.15 |
| Ronnie Rivers | LAR | 3.66 | not mine | 3.47 | 3.47 | +0.00 | 3.47 (E3: no scrape) | 3.47 | +0.00 |
| Ray Davis | BUF | 3.46 | not mine | 4.52 | 4.52 | +0.00 | 4.43 | 4.52 | +0.09 |
| Ameer Abdullah | JAX | 3.27 | not mine | 5.46 | 5.46 | +0.00 | 5.32 | 5.36 | +0.04 |
| Emmett Johnson | KC | 2.97 | team 3 | 9.25 | 9.25 | +0.00 | 8.95 | 9.05 | +0.10 |
| Will Shipley | PHI | 2.90 | not mine | 6.97 | 6.97 | +0.00 | 6.70 | 6.74 | +0.03 |
| Corey Kiner | NE | 2.81 | not mine | 5.26 | 5.26 | +0.00 | 5.16 | 5.20 | +0.04 |
| Keaton Mitchell | LAC | 2.80 | not mine | 5.24 | 5.24 | +0.00 | 5.15 | 5.19 | +0.05 |
| Travis Etienne Jr. | NO | 0.00 | mine (RB) | 13.38 | 13.38 | +0.00 | 13.21 | 13.08 | -0.13 |
| Chase Brown | CIN | 0.00 | mine (bench) | 17.46 | 17.46 | +0.00 | 17.32 | 17.30 | -0.02 |

Largest what-if moves:

| RB | Team | om_ret | Who has him | Today (R3) | With the primary | Move |
|---|---|---|---|---|---|---|
| De'Von Achane | MIA | 0.00 | not mine | 7.78 | 7.21 | -0.57 |
| Michael Carter | TEN | 0.33 | not mine | 3.90 | 3.51 | -0.39 |
| Dameon Pierce | CHI | 1.08 | not mine | 12.49 | 12.14 | -0.35 |
| Zonovan Knight | ARI | 0.39 | not mine | 5.10 | 4.77 | -0.33 |
| Jaylen Wright | MIA | 4.01 | not mine | 6.90 | 7.23 | +0.33 |
| Tyjae Spears | TEN | 0.00 | not mine | 4.01 | 3.73 | -0.28 |
| TreVeyon Henderson | NE | 0.35 | not mine | 3.36 | 3.09 | -0.27 |
| Chris Rodriguez Jr. | JAX | 0.00 | not mine | 3.51 | 3.24 | -0.27 |

- **Owner's board.** Lineup: Etienne Jr. starts at RB (13.4), Chase Brown is on the bench (in doubt, 16.4*), FLEX
  McConkey 10.9 and Bryant 9.0. As served nothing moves, so nothing changes. In the what-if Etienne Jr. drops 0.13
  and Brown 0.02: the RB order, the FLEX choice and the close call are unchanged (Etienne Jr. stays 2+ points above
  either FLEX). Waivers: FAAB left $0 and the plan has no steps, so there is no claim order to change; Khalil Herbert
  (om_ret 4.48) is on the gamble list, which ranks on hit rates, not on this number (+0.24 in the what-if only).

## 4. Wired state, what would reopen it, open points

**Wired state: nothing is wired** (task 3 took the "did not pass" branch, as registered). `git diff origin/main` on
this branch touches only `scripts/dev/rbret/` and `reports/`. `blend_model.RANK_RET_POS` stays `("WR",)` (the owner's
16 Dec word for WR, untouched), `data/blend_switch.json` and `data/own_switch.json` are untouched, nothing was written
to `blend-train`, and RB's walk-forward file and export on `blend-train` are exactly as published. Every served number
is therefore main's (there is no switch to be off or on; the replay above shows the rank-free recipe identical too).

**How it could be switched on: it cannot, from this result.** The registered primary failed bar (c), so no reading of
these numbers adopts it. What would reopen it:

1. **A fresh registration** of the same member change (it is cheap to restate: `scripts/dev/rbret/score.py` already
   runs it), with its bars set before scoring, scored when new graded weeks exist (2027 Weeks 1-4 at the earliest, or
   a season-end full check). If the owner wants the top-24 floor treated differently, that has to be said in the new
   registration, not applied to this one.
2. **The owner's word.** `protocol.verdict` alone says adopt (small win, expected realised +0.022%); bar (c) was this
   registration's own extra floor, missed by 0.08 SE. The owner can choose to override it; nothing in
   `reports/owner_decisions.jsonl` does so today, and a switch changes only on his word.
3. **A diagnostic is not a route.** Several diagnostics read "adopt (sound)" under the rule alone (`served_add_rb`,
   `served_add_ls_rb`, even the placebo `r3m_shuf_rb`), which is exactly why only a pre-registered primary can adopt:
   any of them needs its own registration as a primary. `l2_ret_rb` (om_ret in the median-regression member) was
   never run.

If one of those passes, the wiring is the one section 2.4 lists: om_ret into RB's matrix where `fit_r3m` reads its
extras and onto RB's live rows (today every RB row in the saved live state carries `om_ret: null`, because RB's
export does not ask for it), the drift guard profiling it, `blend_model.RANK_RET_POS` gaining "RB" only on the owner's
word, and an RB-only R3m and recipe rebuild pushed to `blend-train` (no FIELDS_VERSION bump: om_ret is already an
own_model row field).

**Open points.**

- The returner gap as served stays: 53.5% of returner rows score above the number (z +3.2), a backup story, and the
  rank member alone reads them low (59.2% above). Fixing it is still open; this route closed half of it on the
  returners' share but did not lower their miss size (+0.15%, z +0.8).
- The heaviest returners (40+ return yards a game, 254 rows) got worse under every variant with a return term
  (-3.4%, z -2.1 for the primary): any later registration should name that band as a targeted row.
- 2026 Week 12's Base number is held twice and differs (87 rows); the no-input rebuild differs from the published
  R3m on 5 of those rows (largest 0.108). Not traced; it does not touch the verdict (the control is the published
  series).
- Late in a week the RB rank is often stale (the Week 16 board served no ranked RB row; in the frame 1,047 of 7,967
  rows took E3), so any rank-member change reaches fewer live numbers than its backtest rows suggest.
- The saved board does not carry every team's roster, so the replay cannot tell a free agent from a player rostered
  elsewhere offline.

## Review (project manager, 26 Dec 2026)

- **Verdict stands: NOT ADOPTED, nothing wired.** `protocol.verdict` on the registered primary `r3m_ret_rb` says adopt
  on the small-win path (+0.15% pooled with seasons equal, z +3.8, 6 of 6, no guard season); the registered extra bar
  (c), top-24 miss size z >= -1, reads -1.08, so the registered PASS is not met. All seven registered variants are
  reported (six scored, `l2_ret_rb` recorded as not run for call budget).
- **Fresh checker: no gaps.** An agent that saw none of the workers' reasoning rebuilt the frame and all four walks
  into an empty folder and re-ran the scorer: walk outputs differ by 0.0, `score.json` byte-identical, every headline
  number reproduced (n 7,967; returners 2,001; control MAE 4.4471; primary +0.0067 points, z +3.77; pick-right all RB
  z +2.13, top 24 z -0.04; top-24 MAE z -1.08). Its one caveat: the RB matrix comes from the uncommitted version-21
  feature store, so it cannot be rebuilt from committed files alone (the frame's sha256 and the 0.0 parity with the
  published served series support it).
- **Order of registration checked:** the seven register lines are stamped 20:18 UTC (22:18 SAST), the seven result
  lines 20:59 UTC (22:59 SAST); register lines unchanged since their commit.
- **Switches, as at this commit, all as on main:** `blend_model.RANK_RET_POS` = `("WR",)` (owner, 16 Dec 2026: "On,
  push after merge", WR only; no line in `reports/owner_decisions.jsonl` switches RB on); `data/blend_switch.json`
  RB/WR/TE true (owner, 6 Dec 2026: "Turn it on across the board"), not in the diff; `data/own_switch.json` not in the
  diff; `own_model.FIELDS_VERSION` 21, unchanged. The branch changes only `reports/` and `scripts/dev/rbret/`;
  blend-train untouched (push list empty).
- **Tests:** `gate.py --no-numpy --only tests.test_ret_lean tests.test_protocol`: 69 tests OK (8 skipped), re-run at
  review; full gate `--no-numpy --timeout 3000`: 177 modules, 4,390 tests OK (103 skipped), worker and checker.
- **Steps that ran on Opus because Fable was limited:** none.
- **No owner decision conflicted with the brief.**

## Method

- **Frame.** `scripts/dev/rbret/frame.py build` -> `/tmp/claude-0/s/411218860976/scratchpad/rbret/frame_RB.npz`
  (sha256 e50c4726aa4cd448...; meta `frame_meta.json` beside it). **n = 7,967** graded RB rows, 2021-26 (1,370, 1,443,
  1,366, 1,339, 1,380, 1,069), 2026 through Week 15, the latest graded week on the head. Returners (om_ret >= 0.5):
  **2,001** (252, 295, 211, 331, 516, 396); 3,489 rows have any return history.
- **Head.** origin/blend-train `ca55a27d5e0a8a89a007f66131c50fcbe9bd4dc9` ("Blend exports as of 2026 week 16",
  26 Dec 2026): its `wf/RB.json.gz` (inputs tag: fields 21), `bakeoff/champ.json.gz`, labels and benchmarks.
  own_model FIELDS_VERSION 21.
- **Matrix.** The branch publishes no matrix, so `mat_RB.npz` was rebuilt with the training job's own code
  (`dev/bakeoff/data.build`) in a private tree (a `git archive` of this branch) from the version-21 feature store of
  the WR carry-over arm (`wrcarry_on/arms/WRC21`: its 14 label and benchmark files are byte-identical to the head's
  except `lb_2026`, which was taken from the head) and the head's champion file: 11,959 rows, 9,173 graded.
- **Control.** The RB number served today: the ranked recipe R3 where the weekly rank is fresh (own_model.rank_fresh,
  3 days: 6,920 rows), else the rank-free E3 (1,047), each plus its walk-forward median shift (train_blend.shift_const
  rule), floored at 0, then leaned to the Base model by `blend_model.lean_weight_for` (RB: flat share 0.30 + 0.10 x
  the line term; weights 0.30 to 0.40, mean 0.311). Control MAE 4.447.
- **Parity.** The control scores exactly 0 against itself (asserted). Against the published series:
  the same code with the rank on every ranked row reproduces main's standard-library rebuild of the file
  (`train_weekly.guard_served`) on all 7,967 rows, **largest difference 0.0**; the unleaned number equals
  `train_blend.stored_numbers`' shipped number on the 7,947 ranked rows, largest difference 0.0 (on the 20 rows with no
  usable scrape the two published conventions themselves differ, up to 0.63: one serves the filled R3, the other E3;
  the control serves E3). Both walk-forward shifts equal `champcheck.shift` exactly. The registered control (rank only
  when fresh) differs from that published convention on 1,013 rows, by up to 4.68 points.
- **om_ret.** Not an RB matrix or legacy column, so it is joined by season|week|player from own_model's rebuilt rows
  (`fsg.champ.Champion.rows`, the store's own row source and key rule, `frame.py rows`): 7,967 of 7,967 rows joined,
  none null. The same rows reproduce six of the matrix's legacy columns (om_g, om_ppg, om_lead, om_csh_c, om_xpts_cq,
  implied) with largest difference 0.0 on every row, so they are the rows the store was built from.
- **Point-in-time check, five returner rows drawn at random (seed 0).** om_ret recomputed from the player's games
  strictly before the row (this season's and last season's at own_model's PREV_W, one game of 0 as prior) equals the
  row's value exactly; no game at or after the row's week is used.

| Row | om_ret in the row | Recomputed from earlier games | Games used (this season / last) | Latest game used | Return points he scored in the row's own week (not used) |
|---|---|---|---|---|---|
| 2025 Week 8, Khalil Herbert | 0.7448 | 0.7448 | 1 / 11 | 2025 Week 5 | did not play |
| 2025 Week 12, Chuba Hubbard | 0.7081 | 0.7081 | 9 / 15 | 2025 Week 11 | 0.00 |
| 2021 Week 12, Nyheim Hines | 0.9946 | 0.9946 | 11 / 16 | 2021 Week 11 | 1.47 |
| 2024 Week 8, Carson Steele | 1.0762 | 1.0762 | 6 / 0 | 2024 Week 7 | 0.00 |
| 2026 Week 2, Kendre Miller | 2.2577 | 2.2577 | 1 / 7 | 2026 Week 1 | did not play |

- **Tables.** `scripts/dev/rbret/gap.py` (prints every cell for every series season by season; `gap.json` beside the
  frame).

### Open issues for task 2

1. **The Base model's number for 2026 Week 12 exists twice and differs.** The walk-forward file's own `champ` series
   (Weeks 12-15, appended by the weekly job) and the champion file (through Week 12) both hold Week 12: 87 rows, mean
   absolute difference 0.71, largest 1.84. The frame follows `train_weekly.guard_served` and `rainx.frame` (the file's
   series first); `train_blend.Inputs.wf("champ")` reads the matrix first. A recipe rebuild through train_blend must
   show it reproduces the stored E3 and R3 on Weeks 12-15 before it scores anything, and say which it read.
2. **The registered control gates the rank at 3 days; the published served-series rebuilds do not** (1,013 rows
   differ). The frame carries both (`control`, `published`) and the flags (`fresh`, `ranked`, `use_r3`).
3. The arm's `own_model_rows.json.gz` cache stops at 2026 Week 12; the frame does not read it.
4. The head's `lb_2026` already holds Week 16 labels, but the walk-forward file ends at Week 15: Week 16 is not in
   the frame.
