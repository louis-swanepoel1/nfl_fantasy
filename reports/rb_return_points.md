# RB return points

Idea `rb_return_points` (registry `reports/registry/rb_return_points_20261226.jsonl`, registered before any score:
one primary, `r3m_ret_rb`, six diagnostics). Research only; nothing here changes a served number. This file is built
up task by task: section 1 is the frame and the gap as it stands today. **No variant has been scored yet and nothing
has been recorded in the registry.**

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
