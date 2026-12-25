# Season guard: switching a change off when a season turns out like the bad one

> Owner, 25 Dec 2026: "one season clearly worse must be a added as a sort of trigger when throughout a season we can
> see that this season eg: 2027 is the same as 2025 for the rb split. Because I believe the rb split must go on since
> only in one season it was different."

Research only: nothing live changes, no switch is touched. Pre-registration:
`reports/registry/season_guard_20261225.jsonl` (one primary, the performance monitor; everything else a diagnostic).
Scripts: `scripts/dev/seasonguard/frames.py` (the cached paired rows), `scripts/dev/seasonguard/why.py`.

## 1. Why 2025 was different

**The plain answer**

- **2025 was not different on the version that would be switched on.** The "clearly worse" 2025 (z -2.10) is the
  split measured alone, on an older build (pair A->B, one tree seed). On today's build plus RB's split (F->G) 2025
  reads z -0.14, -0.63 and -1.15 on three tree seeds; no season is below -2 on any seed and the weakest season is
  2022, not 2025.
- **Nothing on the rows explains 2025; it is mostly noise.** The whole 2025 loss is 3.6 fantasy points across 1,380
  RB rows (0.003 points a row). Refitting the same arm on another tree seed, with no change at all, moves 2025 by
  z +2.35. In 2025 the split did its own job better than in any other season (his carries and targets were predicted
  1.3% better, z 3.1).
- **One thing lines up and is registered as a diagnostic signal: rookies.** 2025 had the most rookie backs (17% of
  RB rows by Week 6; the earlier seasons' most was 13%), and the season share does not help a rookie's volume (his
  role is still changing). But the 2025 loss did not sit on rookies' rows (0.6 of the 3.6 points), so this is a weak
  lead, not the cause. The performance monitor (section 2) is the main protection.

### 1.1 What was already known (from the registry, nothing newly scored)

The served RB number with and without the split, every graded RB row 2021-26 (7,967 rows; weeks 2-18, 2026 to
Week 15), miss size in % of the error and its z (paired, clustered by team-game). + = the split helped.
`frames.py` rebuilds this from the saved arms and reproduces the registry (A->B 2025 z -2.10, F->G 2026 z +1.95).

| Pair (off -> on) | Pooled % (z) | 2021 % (z) | 2022 % (z) | 2023 % (z) | 2024 % (z) | 2025 % (z) | 2026 % (z) |
|---|---|---|---|---|---|---|---|
| A -> B | -0.014 (-1.12) | -0.005 (-0.16) | -0.018 (-0.64) | -0.034 (-0.93) | +0.012 (+0.37) | -0.056 (-2.10) | +0.026 (+0.90) |
| F -> G | -0.009 (-0.65) | -0.022 (-0.60) | -0.042 (-1.16) | -0.013 (-0.36) | -0.014 (-0.43) | -0.004 (-0.14) | +0.057 (+1.95) |
| Fs2 -> Gs2 | -0.008 (-0.62) | -0.003 (-0.09) | -0.050 (-1.72) | +0.001 (+0.02) | +0.011 (+0.34) | -0.017 (-0.63) | +0.020 (+0.72) |
| Fs3 -> Gs3 | -0.002 (-0.15) | +0.008 (+0.25) | -0.033 (-1.04) | -0.014 (-0.46) | +0.004 (+0.12) | -0.030 (-1.15) | +0.071 (+2.18) |
| F -> Fs2 | +0.009 (+0.83) | -0.007 (-0.21) | -0.006 (-0.23) | +0.018 (+0.68) | -0.031 (-1.73) | +0.041 (+2.35) | +0.046 (+1.77) |

- A = both changes off; B = the share split alone (no R4); F = today's build (WR/TE split + R4, RB's split off);
  G = F + RB's split; s2, s3 = the tree member refitted on seeds 2 and 3.
- **A and B exist on tree seed 1 only.** The folders for A and B on seeds 2 and 3 point at files that were never
  made, so "A->B on three seeds" cannot be shown without a rebuild (not done: the brief says rebuild nothing).
- **Last line: the same arm on two seeds (no change at all).** It reads 2025 at z +2.35 and 2024 at z -1.73. A
  season z of 2 either way is what a reseed alone produces on these rows, so one seed's -2.10 is not evidence.

### 1.2 Miss size and pick-right, season by season

Points of miss a row, the season's total, and pick-right (`scripts/pairwise.py`, the off arm's top 24 a week; close
= within 3 points), off -> on.

| A -> B | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| MAE off | 4.7598 | 4.3240 | 4.1160 | 4.3513 | 4.6590 | 4.4823 |
| MAE on | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6616 | 4.4811 |
| change, points a row | -0.00023 | -0.00078 | -0.00138 | +0.00052 | -0.00259 | +0.00116 |
| change, % (z) | -0.005% (-0.16) | -0.018% (-0.64) | -0.034% (-0.93) | +0.012% (+0.37) | -0.056% (-2.10) | +0.026% (+0.90) |
| season total, points | -0.3 | -1.1 | -1.9 | +0.7 | -3.6 | +1.2 |
| pick-right, all pairs | 59.60 -> 59.75 (4692) | 58.66 -> 58.45 (4692) | 55.46 -> 55.56 (4692) | 58.12 -> 58.16 (4692) | 60.02 -> 59.93 (4692) | 64.40 -> 64.30 (3864) |
| pick-right, close pairs | 55.97 (2295) -> 56.26 (2299) | 54.76 (2649) -> 54.32 (2641) | 52.09 (2822) -> 52.25 (2823) | 53.73 (2791) -> 53.64 (2788) | 54.46 (2333) -> 54.58 (2336) | 55.78 (1773) -> 55.52 (1767) |

| F -> G | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| MAE off | 4.7621 | 4.3245 | 4.1142 | 4.3472 | 4.6625 | 4.4823 |
| MAE on | 4.7631 | 4.3263 | 4.1148 | 4.3478 | 4.6627 | 4.4798 |
| change, points a row | -0.00106 | -0.00184 | -0.00055 | -0.00061 | -0.00017 | +0.00257 |
| change, % (z) | -0.022% (-0.60) | -0.042% (-1.16) | -0.013% (-0.36) | -0.014% (-0.43) | -0.004% (-0.14) | +0.057% (+1.95) |
| season total, points | -1.5 | -2.7 | -0.7 | -0.8 | -0.2 | +2.7 |
| pick-right, all pairs | 60.20 -> 60.20 (4692) | 58.68 -> 58.58 (4692) | 55.69 -> 55.86 (4692) | 58.23 -> 58.57 (4692) | 59.89 -> 59.87 (4692) | 64.49 -> 64.62 (3864) |
| pick-right, close pairs | 56.67 (2303) -> 56.82 (2286) | 54.69 (2667) -> 54.41 (2653) | 51.99 (2814) -> 52.25 (2806) | 53.62 (2800) -> 54.18 (2788) | 54.48 (2343) -> 54.40 (2342) | 55.74 (1767) -> 56.02 (1762) |

| Fs2 -> Gs2 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| MAE off | 4.7624 | 4.3247 | 4.1135 | 4.3485 | 4.6606 | 4.4803 |
| MAE on | 4.7626 | 4.3269 | 4.1135 | 4.3480 | 4.6614 | 4.4794 |
| change, points a row | -0.00015 | -0.00217 | +0.00003 | +0.00049 | -0.00079 | +0.00090 |
| change, % (z) | -0.003% (-0.09) | -0.050% (-1.72) | +0.001% (+0.02) | +0.011% (+0.34) | -0.017% (-0.63) | +0.020% (+0.72) |
| season total, points | -0.2 | -3.1 | +0.0 | +0.7 | -1.1 | +1.0 |
| pick-right, all pairs | 60.05 -> 60.16 (4692) | 58.94 -> 58.66 (4692) | 55.33 -> 55.35 (4692) | 58.23 -> 58.53 (4692) | 60.10 -> 59.97 (4692) | 64.10 -> 64.00 (3864) |
| pick-right, close pairs | 56.68 (2304) -> 56.96 (2284) | 55.13 (2653) -> 54.60 (2655) | 52.10 (2806) -> 52.09 (2803) | 53.70 (2781) -> 54.13 (2774) | 54.68 (2339) -> 54.45 (2337) | 55.50 (1764) -> 55.13 (1765) |

| Fs3 -> Gs3 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| MAE off | 4.7614 | 4.3249 | 4.1131 | 4.3484 | 4.6610 | 4.4827 |
| MAE on | 4.7611 | 4.3263 | 4.1137 | 4.3482 | 4.6624 | 4.4795 |
| change, points a row | +0.00038 | -0.00142 | -0.00058 | +0.00017 | -0.00142 | +0.00317 |
| change, % (z) | +0.008% (+0.25) | -0.033% (-1.04) | -0.014% (-0.46) | +0.004% (+0.12) | -0.030% (-1.15) | +0.071% (+2.18) |
| season total, points | +0.5 | -2.0 | -0.8 | +0.2 | -2.0 | +3.4 |
| pick-right, all pairs | 59.74 -> 59.72 (4692) | 58.81 -> 58.62 (4692) | 55.03 -> 55.14 (4692) | 58.18 -> 58.48 (4692) | 60.04 -> 59.95 (4692) | 64.67 -> 64.67 (3864) |
| pick-right, close pairs | 56.52 (2286) -> 56.56 (2279) | 54.79 (2660) -> 54.40 (2650) | 51.86 (2802) -> 52.00 (2802) | 53.69 (2778) -> 54.09 (2778) | 54.43 (2335) -> 54.46 (2333) | 56.07 (1764) -> 56.02 (1760) |

- 2025 on A->B: the miss grows 0.0026 points a row, 3.6 points over the season. Pick-right on close pairs goes
  **up** in 2025 (54.46% -> 54.58%) while all pairs slip 0.09 points of a per cent. On F->G 2025 is level on both
  (-0.2 points of miss; close pairs 54.48% -> 54.40%).
- 2026 is one season among six: it is the best season for the split on every pair (z +0.7 to +2.2).

### 1.3 Where the 2025 loss sits

Season total of the miss change in points (z, rows). 15 cuts x 6 seasons x 2 pairs: about nine cells beyond z 2 are
expected by chance alone.

### A -> B: season total of the miss change in points (z, rows), by cut

| Cut | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| all rows | -0.3 (z -0.16, 1370) | -1.1 (z -0.64, 1443) | -1.9 (z -0.93, 1366) | +0.7 (z +0.37, 1339) | -3.6 (z -2.10, 1380) | +1.2 (z +0.90, 1069) |
| weeks 2-6 | -0.1 (z -0.08, 391) | +0.0 (z +0.03, 409) | -0.2 (z -0.23, 366) | +0.2 (z +0.33, 359) | -0.5 (z -0.65, 385) | -0.1 (z -0.20, 367) |
| weeks 7-12 | -0.1 (z -0.09, 473) | -0.7 (z -0.63, 486) | -0.9 (z -0.97, 484) | +0.4 (z +0.37, 471) | -2.1 (z -2.07, 464) | +1.7 (z +1.66, 452) |
| weeks 13-18 | -0.1 (z -0.11, 506) | -0.4 (z -0.46, 548) | -0.7 (z -0.49, 516) | +0.0 (z +0.03, 509) | -1.0 (z -0.87, 531) | -0.3 (z -0.56, 250) |
| volume number moved 0.05+ | +0.3 (z +0.20, 667) | -0.9 (z -0.66, 709) | -0.5 (z -0.33, 680) | +1.2 (z +0.66, 727) | -1.8 (z -1.22, 674) | +0.8 (z +0.70, 504) |
| volume number moved less | -0.6 (z -0.45, 703) | -0.2 (z -0.22, 734) | -1.4 (z -1.26, 686) | -0.5 (z -0.56, 612) | -1.8 (z -1.95, 706) | +0.4 (z +0.43, 565) |
| split raised his volume 0.05+ | -0.2 (z -0.22, 276) | -0.4 (z -0.45, 352) | -0.6 (z -0.61, 352) | +1.5 (z +1.06, 404) | -0.0 (z -0.00, 335) | -0.1 (z -0.11, 233) |
| split lowered his volume 0.05+ | +0.5 (z +0.38, 391) | -0.5 (z -0.44, 357) | +0.1 (z +0.07, 328) | -0.3 (z -0.26, 323) | -1.8 (z -1.64, 339) | +0.9 (z +1.07, 271) |
| served number went up | -0.6 (z -0.45, 586) | -1.0 (z -0.89, 756) | -1.3 (z -1.04, 700) | +0.8 (z +0.52, 689) | -0.7 (z -0.55, 634) | +2.1 (z +2.21, 556) |
| served number went down | +0.3 (z +0.18, 769) | -0.1 (z -0.11, 663) | -0.6 (z -0.42, 620) | -0.1 (z -0.05, 620) | -2.9 (z -2.70, 704) | -0.9 (z -0.89, 499) |
| the week's top 24 | -0.5 (z -0.34, 408) | -0.5 (z -0.45, 408) | +0.2 (z +0.13, 408) | -0.8 (z -0.59, 408) | -1.8 (z -1.52, 408) | +0.2 (z +0.20, 336) |
| the rest | +0.1 (z +0.10, 962) | -0.6 (z -0.46, 1035) | -2.1 (z -1.61, 958) | +1.5 (z +1.17, 931) | -1.8 (z -1.44, 972) | +1.1 (z +0.96, 733) |
| his games this season under 4 | -0.1 (z -0.09, 392) | -0.3 (z -0.37, 419) | -0.6 (z -0.70, 392) | +0.3 (z +0.49, 343) | -0.3 (z -0.37, 374) | +0.0 (z +0.05, 365) |
| 4 or 5 games | +0.3 (z +0.36, 251) | -0.1 (z -0.22, 238) | +0.3 (z +0.47, 221) | -0.2 (z -0.36, 214) | -1.0 (z -2.05, 216) | +0.5 (z +0.70, 202) |
| 6 or more games | -0.5 (z -0.37, 727) | -0.7 (z -0.48, 786) | -1.5 (z -0.97, 753) | +0.6 (z +0.33, 782) | -2.3 (z -1.57, 790) | +0.7 (z +0.66, 502) |
| ten worst team-games, points | -2.8 of -0.3 (256 games) | -2.7 of -1.1 (255 games) | -3.3 of -1.9 (256 games) | -2.4 of +0.7 (256 games) | -2.7 of -3.6 (256 games) | -2.1 of +1.2 (208 games) |
| ten best team-games, points | +2.6 | +2.4 | +2.9 | +2.8 | +2.0 | +2.0 |
| z without the ten worst | z +1.43 | z +1.07 | z +0.82 | z +1.79 | z -0.62 | z +2.89 |
| z without the ten worst and ten best | z -0.11 | z -0.65 | z -1.02 | z +0.22 | z -2.20 | z +1.39 |

### F -> G: season total of the miss change in points (z, rows), by cut

| Cut | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| all rows | -1.5 (z -0.60, 1370) | -2.7 (z -1.16, 1443) | -0.7 (z -0.36, 1366) | -0.8 (z -0.43, 1339) | -0.2 (z -0.14, 1380) | +2.7 (z +1.95, 1069) |
| weeks 2-6 | -1.5 (z -1.22, 391) | -0.2 (z -0.11, 409) | -0.3 (z -0.28, 366) | -0.2 (z -0.33, 359) | +0.3 (z +0.36, 385) | -0.4 (z -0.57, 367) |
| weeks 7-12 | -0.1 (z -0.07, 473) | -1.3 (z -1.17, 486) | +0.5 (z +0.45, 484) | -0.3 (z -0.23, 471) | -0.9 (z -0.83, 464) | +1.5 (z +1.41, 452) |
| weeks 13-18 | +0.2 (z +0.21, 506) | -1.1 (z -1.05, 548) | -0.9 (z -0.63, 516) | -0.3 (z -0.23, 509) | +0.3 (z +0.30, 531) | +1.6 (z +2.99, 250) |
| volume number moved 0.05+ | -0.1 (z -0.05, 667) | -1.8 (z -1.05, 709) | -0.4 (z -0.23, 680) | +0.9 (z +0.52, 727) | -0.0 (z -0.03, 674) | +2.1 (z +1.96, 504) |
| volume number moved less | -1.4 (z -0.88, 703) | -0.9 (z -0.59, 734) | -0.3 (z -0.29, 686) | -1.7 (z -2.17, 612) | -0.2 (z -0.19, 706) | +0.7 (z +0.70, 565) |
| split raised his volume 0.05+ | -0.2 (z -0.25, 276) | +0.0 (z +0.01, 352) | -0.2 (z -0.14, 352) | +1.0 (z +0.75, 404) | +0.7 (z +0.83, 335) | +1.5 (z +2.24, 233) |
| split lowered his volume 0.05+ | +0.1 (z +0.10, 391) | -1.8 (z -1.55, 357) | -0.2 (z -0.19, 328) | -0.1 (z -0.08, 323) | -0.8 (z -0.70, 339) | +0.6 (z +0.68, 271) |
| served number went up | -1.8 (z -1.41, 638) | -2.5 (z -1.61, 773) | -1.1 (z -0.78, 739) | -0.3 (z -0.21, 716) | +0.5 (z +0.39, 737) | +2.7 (z +2.85, 586) |
| served number went down | +0.4 (z +0.17, 717) | -0.1 (z -0.09, 644) | +0.3 (z +0.24, 579) | -0.5 (z -0.40, 594) | -0.8 (z -0.82, 600) | +0.0 (z +0.02, 467) |
| the week's top 24 | -2.3 (z -1.58, 408) | -1.3 (z -0.81, 408) | +0.9 (z +0.59, 408) | -1.3 (z -0.90, 408) | -0.4 (z -0.30, 408) | +0.6 (z +0.67, 336) |
| the rest | +0.8 (z +0.43, 962) | -1.3 (z -0.87, 1035) | -1.7 (z -1.25, 958) | +0.4 (z +0.33, 931) | +0.1 (z +0.12, 972) | +2.1 (z +1.87, 733) |
| his games this season under 4 | -1.0 (z -0.87, 392) | -1.8 (z -1.34, 419) | -0.6 (z -0.64, 392) | -0.3 (z -0.51, 343) | +0.4 (z +0.54, 374) | -0.1 (z -0.15, 365) |
| 4 or 5 games | -0.5 (z -0.42, 251) | +1.9 (z +1.77, 238) | +0.2 (z +0.21, 221) | -0.1 (z -0.14, 214) | -0.6 (z -1.03, 216) | +0.2 (z +0.31, 202) |
| 6 or more games | +0.0 (z +0.00, 727) | -2.8 (z -1.95, 786) | -0.3 (z -0.16, 753) | -0.4 (z -0.25, 782) | -0.1 (z -0.07, 790) | +2.6 (z +2.46, 502) |
| ten worst team-games, points | -3.6 of -1.5 (256 games) | -3.4 of -2.7 (255 games) | -3.0 of -0.7 (256 games) | -2.6 of -0.8 (256 games) | -2.5 of -0.2 (256 games) | -2.2 of +2.7 (208 games) |
| ten best team-games, points | +3.6 | +3.2 | +2.9 | +2.5 | +2.1 | +2.2 |
| z without the ten worst | z +1.00 | z +0.38 | z +1.23 | z +1.03 | z +1.49 | z +4.32 |
| z without the ten worst and ten best | z -0.91 | z -1.47 | z -0.41 | z -0.50 | z +0.12 | z +2.88 |

- **A->B, 2025:** the loss is in weeks 7-12 (-2.1 of -3.6, z -2.07), on rows whose number the split lowered
  (-2.9, z -2.70) and it is spread evenly over the top 24 and the rest (-1.8 each). Half of it is on rows whose
  volume number hardly moved (-1.8, z -1.95): rows the split itself did not touch, which changed only because the
  model was refitted. That is the mark of refit noise, not of the split.
- **Not a few games:** the ten worst team-games hold 2.7 points in 2025, the same as in every season (2.1 to 3.3),
  and the ten best give back 2.0. Without both ends 2025 is still z -2.20: a small, even drift, not an accident in a
  handful of games.
- **F->G, 2025:** none of these cuts is below z -1.03. The cells that stand out on F->G are 2026's (all positive).

**Does the same loss repeat when the split is measured again?**

### Does the loss repeat? Correlation of the row-by-row miss change between two measurements of the same split

| Pairs compared | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| A->B v F->G, rows | +0.35 | +0.61 | +0.46 | +0.89 | +0.86 | +0.39 |
| A->B v F->G, team-games | +0.28 | +0.64 | +0.50 | +0.86 | +0.86 | +0.36 |
| F->G v Fs2->Gs2, rows | +0.50 | +0.80 | +0.75 | +0.94 | +0.91 | +0.49 |
| F->G v Fs2->Gs2, team-games | +0.52 | +0.81 | +0.78 | +0.92 | +0.92 | +0.42 |
| F->G v Fs3->Gs3, rows | +0.43 | +0.50 | +0.51 | +0.92 | +0.87 | +0.46 |
| F->G v Fs3->Gs3, team-games | +0.36 | +0.54 | +0.57 | +0.89 | +0.87 | +0.33 |
| Fs2->Gs2 v Fs3->Gs3, rows | +0.29 | +0.53 | +0.71 | +0.95 | +0.90 | +0.45 |
| Fs2->Gs2 v Fs3->Gs3, team-games | +0.22 | +0.60 | +0.71 | +0.95 | +0.89 | +0.45 |
| seed noise (F->Fs2) v A->B, rows | -0.08 | -0.00 | -0.07 | +0.05 | +0.09 | -0.09 |

Size of the moves (mean absolute change of the served number, points):

| Pair | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| A -> B | 0.0434 | 0.0316 | 0.0345 | 0.0405 | 0.0323 | 0.0352 |
| F -> G | 0.0434 | 0.0403 | 0.0363 | 0.0424 | 0.0332 | 0.0319 |
| Fs2 -> Gs2 | 0.0439 | 0.0340 | 0.0282 | 0.0394 | 0.0323 | 0.0325 |
| Fs3 -> Gs3 | 0.0405 | 0.0368 | 0.0296 | 0.0393 | 0.0321 | 0.0359 |
| F -> Fs2 | 0.0389 | 0.0296 | 0.0293 | 0.0219 | 0.0217 | 0.0282 |
| A -> F | 0.0907 | 0.0795 | 0.0698 | 0.0515 | 0.0527 | 0.0545 |
| B -> G | 0.0875 | 0.0778 | 0.0629 | 0.0492 | 0.0502 | 0.0485 |

| A->B z by season if the R4 change is laid over it (B->G is R4 on the split arm, A->F on the plain arm) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| A -> B | -0.005% (-0.16) | -0.018% (-0.64) | -0.034% (-0.93) | +0.012% (+0.37) | -0.056% (-2.10) | +0.026% (+0.90) |
| F -> G | -0.022% (-0.60) | -0.042% (-1.16) | -0.013% (-0.36) | -0.014% (-0.43) | -0.004% (-0.14) | +0.057% (+1.95) |
| A -> F | -0.047% (-0.65) | -0.011% (-0.17) | +0.043% (+0.59) | +0.094% (+1.97) | -0.074% (-1.72) | -0.001% (-0.02) |
| B -> G | -0.065% (-0.96) | -0.036% (-0.54) | +0.063% (+0.97) | +0.068% (+1.56) | -0.022% (-0.55) | +0.030% (+0.65) |
| A -> G | -0.069% (-1.00) | -0.054% (-0.74) | +0.029% (+0.39) | +0.080% (+1.39) | -0.078% (-1.62) | +0.056% (+1.11) |

- Row by row the two measurements agree well in 2024 and 2025 (correlation 0.86 to 0.95: the split moves the same
  backs the same way), yet the season totals differ (-3.6 on A->B, -0.2 / -1.1 / -2.0 on F->G's three seeds). The
  rows agree; the sum is a small difference of large cancelling parts, and R4 or a reseed shifts it by as much as
  the whole effect.
- Last table: R4 itself reads 2025 at z -1.72 on the plain arm (A->F) and -0.55 on the split arm (B->G). The two
  changes share 2025's wobble; neither owns it.

### 1.4 What the split acts on, 2025 against the other seasons

RB rows, six seasons side by side. "Apart" = 2025 more than 2 SD from the other five seasons' spread. Rank 1 or 6 of
six is **not** enough (one season in three is first or last on any reading). The last column names the season
furthest from the rest on that reading: it is usually 2021 or 2026 (a short season), not 2025.

| Reading | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2025 against the other five | season furthest from the rest (SD) |
|---|---|---|---|---|---|---|---|---|
| rows a season | 1370 | 1443 | 1366 | 1339 | 1380 | 1069 | +0.4 SD, rank 2 of 6 | 2026 (-8.1) |
| share of rows the split moves (volume 0.05+) | 0.487 | 0.491 | 0.498 | 0.543 | 0.488 | 0.471 | -0.4 SD, rank 4 of 6 | 2024 (+5.7) |
| mean size of the volume move, moved rows | 0.776 | 0.729 | 0.760 | 0.752 | 0.800 | 0.685 | +1.7 SD, rank 1 of 6 | 2026 (-2.9) |
| mean signed volume move, moved rows | -0.212 | -0.097 | +0.012 | +0.081 | -0.076 | -0.079 | -0.2 SD, rank 3 of 6 | 2021 (-2.4) |
| share of rows before his 4th game (targets: window alone) | 0.286 | 0.290 | 0.287 | 0.256 | 0.271 | 0.341 | -0.7 SD, rank 5 of 6 | 2026 (+4.4) |
| share of rows before his 6th game (carries: window alone) | 0.469 | 0.455 | 0.449 | 0.416 | 0.428 | 0.530 | -0.9 SD, rank 5 of 6 | 2026 (+4.0) |
| mean games played before the row | 6.45 | 6.63 | 6.77 | 7.07 | 7.06 | 5.58 | +1.0 SD, rank 2 of 6 | 2026 (-4.5) |
| games played, moved rows | 8.89 | 9.29 | 9.39 | 9.31 | 9.72 | 7.68 | +1.1 SD, rank 1 of 6 | 2026 (-5.5) |
| volume number v his actual carries + targets: error gained by the split, %, all rows | +0.18 | +0.75 | +1.18 | +1.01 | +1.27 | +0.71 | +1.3 SD, rank 1 of 6 | 2021 (-3.2) |
|   its z, all rows | +0.4 | +2.0 | +3.2 | +2.7 | +3.1 | +1.9 | +1.0 SD, rank 2 of 6 | 2021 (-3.6) |
| volume number v his actual carries + targets: error gained by the split, %, rows the split moves | +0.37 | +1.61 | +2.30 | +1.81 | +2.51 | +1.50 | +1.4 SD, rank 1 of 6 | 2021 (-3.6) |
|   its z, rows the split moves | +0.4 | +2.0 | +3.3 | +2.7 | +3.1 | +1.9 | +0.9 SD, rank 2 of 6 | 2021 (-3.6) |
| volume error without the split (carries + targets a row) | 5.189 | 5.142 | 4.666 | 4.648 | 4.624 | 4.833 | -1.1 SD, rank 6 of 6 | 2021 (+1.9) |
| game-to-game change in his targets (mean absolute) | 1.826 | 1.624 | 1.579 | 1.532 | 1.433 | 1.542 | -1.6 SD, rank 6 of 6 | 2021 (+4.0) |
| game-to-game change in his carries (mean absolute) | 4.334 | 3.893 | 3.846 | 4.072 | 3.923 | 4.059 | -0.6 SD, rank 4 of 6 | 2021 (+3.7) |
| game-to-game change in his snap share (mean absolute) | 0.137 | 0.122 | 0.111 | 0.125 | 0.111 | 0.121 | -1.3 SD, rank 6 of 6 | 2021 (+2.8) |
| week-to-week change in his target share (window) | 0.0139 | 0.0126 | 0.0120 | 0.0128 | 0.0116 | 0.0141 | -1.6 SD, rank 6 of 6 | 2026 (+1.8) |
| week-to-week change in his carry share (window) | 0.0668 | 0.0517 | 0.0508 | 0.0601 | 0.0471 | 0.0598 | -1.6 SD, rank 6 of 6 | 2021 (+2.2) |
| targets as a share of a back's touches + targets | 0.223 | 0.215 | 0.212 | 0.197 | 0.198 | 0.196 | -0.9 SD, rank 4 of 6 | 2021 (+2.2) |
| targets a row | 2.24 | 2.03 | 2.09 | 1.95 | 1.94 | 2.05 | -1.2 SD, rank 6 of 6 | 2021 (+3.5) |
| carries a row | 7.80 | 7.41 | 7.77 | 7.96 | 7.87 | 8.41 | +0.0 SD, rank 3 of 6 | 2026 (+3.1) |
| actual points a row | 8.68 | 8.03 | 7.97 | 8.60 | 8.95 | 9.15 | +0.9 SD, rank 2 of 6 | 2023 (-1.7) |
| served MAE (arm A) | 4.760 | 4.324 | 4.116 | 4.351 | 4.659 | 4.482 | +1.1 SD, rank 2 of 6 | 2023 (-2.1) |
| team-weeks whose top back's carry share is under 50% | 0.288 | 0.243 | 0.242 | 0.178 | 0.201 | 0.202 | -0.7 SD, rank 5 of 6 | 2021 (+2.6) |
| team-weeks whose top back's carry share is under 40% | 0.127 | 0.100 | 0.070 | 0.055 | 0.088 | 0.087 | +0.0 SD, rank 3 of 6 | 2021 (+2.7) |
| rows on a committee team (the matrix's flag) | 0.341 | 0.270 | 0.244 | 0.267 | 0.239 | 0.263 | -1.0 SD, rank 6 of 6 | 2021 (+6.1) |
| rows of a back just returned from injury | 0.238 | 0.177 | 0.184 | 0.177 | 0.131 | 0.181 | -2.3 SD, rank 6 of 6 **apart** | 2021 (+3.1) |
| rows after missed games this season (om_miss) | 0.156 | 0.124 | 0.138 | 0.112 | 0.093 | 0.109 | -1.7 SD, rank 6 of 6 | 2021 (+2.5) |
| rows with a teammate out (vacated role) | 0.379 | 0.427 | 0.392 | 0.368 | 0.418 | 0.436 | +0.6 SD, rank 3 of 6 | 2024 (-1.7) |
| rows with a carry-share teammate out | 0.656 | 0.620 | 0.577 | 0.580 | 0.602 | 0.634 | -0.3 SD, rank 4 of 6 | 2021 (+2.2) |
| mean vacated role | 0.4608 | 0.4289 | 0.4514 | 0.4648 | 0.4240 | 0.5238 | -1.2 SD, rank 6 of 6 | 2026 (+4.2) |
| rookie rows | 0.131 | 0.166 | 0.138 | 0.108 | 0.175 | 0.079 | +1.5 SD, rank 1 of 6 | 2026 (-2.4) |
| rows in his first two seasons | 0.280 | 0.288 | 0.324 | 0.297 | 0.283 | 0.257 | -0.2 SD, rank 4 of 6 | 2023 (+2.9) |
| depth-chart starter rows | 0.386 | 0.401 | 0.400 | 0.394 | 0.346 | 0.360 | -2.5 SD, rank 6 of 6 **apart** | 2025 (-2.5) |
| team's implied points | 23.27 | 21.98 | 21.52 | 22.34 | 22.56 | 22.35 | +0.4 SD, rank 2 of 6 | 2021 (+2.8) |

What it says:

- **Games played.** 27% of 2025's rows are before a back's 4th game and 43% before his 6th: inside the other
  seasons' range (2026 is the outlier, a shorter season so far). Not apart.
- **The step itself.** `vol` is the only input the split moves in these files (the own model's share columns are
  the same in every arm), so the test is the volume number against his actual carries + targets. The split improved
  it in every season, and **most in 2025** (+1.27%, z 3.1; +2.5% on the rows it moves). 2021 is the odd season here
  (+0.18%), not 2025. So in 2025 the split was right about volume and the points still read worse: the loss is not
  the split misreading roles.
- **How much roles moved.** 2025 was the **calmest** season on all five readings (game-to-game targets, snap share,
  week-to-week target and carry share: rank 6 of 6, each 1.3 to 1.6 SD under the others). Not apart by the 2 SD
  rule, but the direction is the opposite of what would hurt a season share.
- **Carry and target mix:** not apart (targets 19.8% of a back's work; 2024 and 2026 the same).
- **Committees:** not apart (top back under 50% of carries in 20% of team-weeks; 18% to 29% elsewhere).
- **Returns and teammates out:** fewest backs just back from injury (13.1% of rows, -2.3 SD: apart) and fewest
  depth-chart starters among the rows (34.6%, -2.5 SD: apart); teammates out not apart. On rows, backs returning
  from injury are where the split does **best** (F->G pooled +4.0 points, z +2.0), so fewer of them means a little
  less help, not harm.
- **Rookies:** most rookie rows of the six seasons (17.5%; +1.5 SD, not apart by the rule).

With 35 readings, one or two "apart" at 2 SD are expected by chance. Two were found.

**Which readings line up with the split's season result?** (six points each: a lead at best)

Six seasons only: rank correlation of each reading with the split's season z (A->B / F->G, the three seeds' mean)
| Reading | A->B | F->G mean |
|---|---|---|
| rows a season | -0.71 | -0.94 |
| share of rows the split moves (volume 0.05+) | -0.26 | -0.26 |
| mean size of the volume move, moved rows | -0.71 | -0.37 |
| mean signed volume move, moved rows | -0.09 | +0.20 |
| share of rows before his 4th game (targets: window alone) | +0.26 | +0.03 |
| share of rows before his 6th game (carries: window alone) | +0.43 | +0.26 |
| mean games played before the row | -0.43 | -0.26 |
| games played, moved rows | -0.83 | -0.54 |
| volume number v his actual carries + targets: error gained by the split, %, all rows | -0.71 | -0.43 |
|   its z, all rows | -0.66 | -0.37 |
| volume number v his actual carries + targets: error gained by the split, %, rows the split moves | -0.71 | -0.43 |
|   its z, rows the split moves | -0.66 | -0.37 |
| volume error without the split (carries + targets a row) | +0.37 | +0.03 |
| game-to-game change in his targets (mean absolute) | +0.14 | -0.14 |
| game-to-game change in his carries (mean absolute) | +0.60 | +0.60 |
| game-to-game change in his snap share (mean absolute) | +0.60 | +0.31 |
| week-to-week change in his target share (window) | +0.94 | +0.77 |
| week-to-week change in his carry share (window) | +0.77 | +0.60 |
| targets as a share of a back's touches + targets | -0.43 | -0.60 |
| targets a row | +0.26 | +0.26 |
| carries a row | +0.60 | +0.83 |
| actual points a row | +0.37 | +0.49 |
| served MAE (arm A) | +0.14 | +0.26 |
| team-weeks whose top back's carry share is under 50% | -0.09 | -0.31 |
| team-weeks whose top back's carry share is under 40% | -0.20 | -0.43 |
| rows on a committee team (the matrix's flag) | +0.49 | +0.09 |
| rows of a back just returned from injury | +0.37 | +0.49 |
| rows after missed games this season (om_miss) | +0.03 | -0.09 |
| rows with a teammate out (vacated role) | +0.03 | -0.14 |
| rows with a carry-share teammate out | +0.43 | +0.20 |
| mean vacated role | +0.94 | +0.94 |
| rookie rows | -0.94 | -0.94 |
| rows in his first two seasons | -0.43 | -0.37 |
| depth-chart starter rows | -0.03 | -0.37 |
| team's implied points | +0.14 | +0.26 |

(with six points a rank correlation needs 0.83+ to be worth a look at all (5% two-sided is 0.886), and 35 readings are tried, so two or three will pass by chance.)

Three pass 0.83 on both pairs: rookie rows (-0.94 / -0.94), mean vacated role (+0.94 / +0.94) and rows a season
(2026's short season). Each was then tested where a real cause must show, on the rows:

### A -> B
| Rows | Pooled 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| rookie, split on (4+ games) | -2.0 (z -1.45, 833) | -0.2 (z -0.24, 147) | -0.6 (z -1.37, 178) | +0.8 (z +1.46, 141) | -0.8 (z -1.60, 119) | -0.6 (z -1.01, 188) | -0.7 (z -1.24, 60) |
| not a rookie, split on | -1.9 (z -0.52, 4849) | -0.0 (z -0.03, 831) | -0.2 (z -0.14, 846) | -2.1 (z -1.24, 833) | +1.2 (z +0.68, 877) | -2.7 (z -1.90, 818) | +1.9 (z +1.65, 644) |
| rookie, any game | -1.8 (z -1.14, 1079) | -0.5 (z -0.68, 180) | -0.0 (z -0.02, 240) | +1.0 (z +1.53, 188) | -0.9 (z -1.64, 145) | -0.5 (z -0.77, 242) | -0.8 (z -1.42, 84) |
| not a rookie, any game | -3.2 (z -0.76, 6888) | +0.2 (z +0.12, 1190) | -1.1 (z -0.66, 1203) | -2.9 (z -1.47, 1178) | +1.6 (z +0.85, 1194) | -3.1 (z -1.96, 1138) | +2.0 (z +1.57, 985) |
| teammate out (vacated role), split on | -0.2 (z -0.08, 2389) | +1.2 (z +1.02, 392) | -0.5 (z -0.39, 440) | -0.7 (z -0.48, 415) | -0.5 (z -0.34, 377) | -1.3 (z -1.41, 449) | +1.5 (z +1.63, 316) |
| nobody out, split on | -3.7 (z -1.43, 3293) | -1.4 (z -1.15, 586) | -0.3 (z -0.34, 584) | -0.6 (z -0.62, 559) | +0.9 (z +0.70, 619) | -2.0 (z -1.71, 557) | -0.3 (z -0.37, 388) |
| depth-chart starter, split on | -2.0 (z -0.73, 2323) | +1.2 (z +1.01, 405) | -0.9 (z -0.83, 448) | -1.5 (z -1.13, 409) | -0.2 (z -0.17, 406) | -2.3 (z -2.06, 377) | +1.6 (z +2.08, 278) |
| not the starter, split on | -1.9 (z -0.69, 3359) | -1.4 (z -1.10, 573) | +0.1 (z +0.13, 576) | +0.2 (z +0.20, 565) | +0.6 (z +0.48, 590) | -1.0 (z -1.03, 629) | -0.4 (z -0.38, 426) |
| back from injury, split on | +0.2 (z +0.14, 1211) | +0.7 (z +0.82, 280) | +0.1 (z +0.14, 212) | +0.4 (z +0.59, 209) | -0.3 (z -0.42, 209) | -0.5 (z -1.06, 148) | -0.1 (z -0.25, 153) |
| not a returner, split on | -4.2 (z -1.16, 4471) | -0.9 (z -0.64, 698) | -0.9 (z -0.63, 812) | -1.7 (z -1.05, 765) | +0.7 (z +0.43, 787) | -2.8 (z -1.94, 858) | +1.4 (z +1.11, 551) |
| committee team, split on | +0.8 (z +0.37, 1559) | -0.4 (z -0.34, 356) | +0.5 (z +0.80, 261) | +1.5 (z +1.65, 246) | -0.1 (z -0.08, 271) | -0.6 (z -0.86, 243) | -0.2 (z -0.36, 182) |
| no committee, split on | -4.7 (z -1.39, 4123) | +0.2 (z +0.14, 622) | -1.3 (z -1.01, 763) | -2.8 (z -1.80, 728) | +0.4 (z +0.28, 725) | -2.7 (z -1.99, 763) | +1.5 (z +1.32, 522) |

### F -> G
| Rows | Pooled 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| rookie, split on (4+ games) | -1.0 (z -0.65, 833) | +0.2 (z +0.23, 147) | -0.1 (z -0.23, 178) | +0.5 (z +0.90, 141) | -1.1 (z -1.74, 119) | +0.1 (z +0.17, 188) | -0.6 (z -1.09, 60) |
| not a rookie, split on | +1.2 (z +0.31, 4849) | -0.7 (z -0.35, 831) | -0.7 (z -0.44, 846) | -0.6 (z -0.34, 833) | +0.6 (z +0.31, 877) | -0.8 (z -0.54, 818) | +3.5 (z +3.04, 644) |
| rookie, any game | -1.0 (z -0.55, 1079) | +0.4 (z +0.40, 180) | -0.1 (z -0.09, 240) | +0.7 (z +1.08, 188) | -1.2 (z -1.87, 145) | +0.0 (z +0.06, 242) | -0.8 (z -1.34, 84) |
| not a rookie, any game | -2.2 (z -0.48, 6888) | -1.8 (z -0.85, 1190) | -2.6 (z -1.22, 1203) | -1.4 (z -0.72, 1178) | +0.4 (z +0.20, 1194) | -0.3 (z -0.17, 1138) | +3.6 (z +2.75, 985) |
| teammate out (vacated role), split on | +1.3 (z +0.42, 2389) | +0.3 (z +0.18, 392) | -0.5 (z -0.37, 440) | -1.0 (z -0.69, 415) | +0.0 (z +0.01, 377) | +0.2 (z +0.23, 449) | +2.4 (z +2.43, 316) |
| nobody out, split on | -1.2 (z -0.40, 3293) | -0.7 (z -0.49, 586) | -0.3 (z -0.30, 584) | +0.9 (z +0.84, 559) | -0.5 (z -0.42, 619) | -0.9 (z -0.79, 557) | +0.5 (z +0.54, 388) |
| depth-chart starter, split on | -1.3 (z -0.43, 2323) | -0.8 (z -0.60, 405) | -1.3 (z -0.90, 448) | +0.2 (z +0.12, 409) | -0.4 (z -0.34, 406) | -0.7 (z -0.58, 377) | +1.8 (z +2.77, 278) |
| not the starter, split on | +1.5 (z +0.50, 3359) | +0.4 (z +0.22, 573) | +0.5 (z +0.43, 576) | -0.3 (z -0.25, 565) | -0.1 (z -0.06, 590) | +0.0 (z +0.00, 629) | +1.1 (z +0.94, 426) |
| back from injury, split on | +4.0 (z +2.04, 1211) | +1.9 (z +1.51, 280) | +0.8 (z +1.22, 212) | +0.6 (z +0.79, 209) | -0.4 (z -0.51, 209) | -0.2 (z -0.49, 148) | +1.3 (z +2.15, 153) |
| not a returner, split on | -3.8 (z -0.98, 4471) | -2.4 (z -1.28, 698) | -1.7 (z -1.04, 812) | -0.7 (z -0.43, 765) | -0.1 (z -0.07, 787) | -0.5 (z -0.32, 858) | +1.6 (z +1.37, 551) |
| committee team, split on | +4.0 (z +1.67, 1559) | +0.6 (z +0.44, 356) | +1.4 (z +1.36, 261) | +2.4 (z +2.67, 246) | -0.7 (z -0.74, 271) | +0.1 (z +0.09, 243) | +0.3 (z +0.39, 182) |
| no committee, split on | -3.8 (z -1.04, 4123) | -1.1 (z -0.66, 622) | -2.3 (z -1.56, 763) | -2.5 (z -1.53, 728) | +0.2 (z +0.11, 725) | -0.7 (z -0.53, 763) | +2.6 (z +2.35, 522) |

### Fs2 -> Gs2
| Rows | Pooled 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| rookie, split on (4+ games) | -3.3 (z -2.27, 833) | -1.0 (z -1.20, 147) | -0.5 (z -1.06, 178) | -0.1 (z -0.21, 141) | -0.7 (z -1.13, 119) | -0.1 (z -0.23, 188) | -0.9 (z -1.65, 60) |
| not a rookie, split on | +2.4 (z +0.65, 4849) | +2.3 (z +1.23, 831) | -0.8 (z -0.57, 846) | -0.7 (z -0.47, 833) | +1.2 (z +0.69, 877) | -1.0 (z -0.68, 818) | +1.4 (z +1.29, 644) |
| rookie, any game | -3.3 (z -2.07, 1079) | -0.9 (z -0.95, 180) | -0.6 (z -1.07, 240) | +0.2 (z +0.37, 188) | -0.7 (z -1.23, 145) | -0.4 (z -0.59, 242) | -0.9 (z -1.55, 84) |
| not a rookie, any game | +0.5 (z +0.12, 6888) | +0.6 (z +0.29, 1190) | -2.6 (z -1.49, 1203) | -0.2 (z -0.10, 1178) | +1.4 (z +0.74, 1194) | -0.7 (z -0.44, 1138) | +1.9 (z +1.59, 985) |
| teammate out (vacated role), split on | -0.5 (z -0.16, 2389) | +1.6 (z +1.09, 392) | -0.5 (z -0.40, 440) | -1.6 (z -1.23, 415) | +0.1 (z +0.05, 377) | +0.0 (z +0.01, 449) | -0.0 (z -0.00, 316) |
| nobody out, split on | -0.5 (z -0.18, 3293) | -0.3 (z -0.24, 586) | -0.8 (z -0.87, 584) | +0.9 (z +1.18, 559) | +0.5 (z +0.42, 619) | -1.1 (z -0.99, 557) | +0.4 (z +0.56, 388) |
| depth-chart starter, split on | -3.5 (z -1.21, 2323) | -1.2 (z -0.81, 405) | -1.7 (z -1.42, 448) | -0.7 (z -0.59, 409) | -0.1 (z -0.05, 406) | -1.2 (z -1.03, 377) | +1.3 (z +1.89, 278) |
| not the starter, split on | +2.6 (z +0.93, 3359) | +2.4 (z +1.53, 573) | +0.4 (z +0.52, 576) | -0.1 (z -0.09, 565) | +0.6 (z +0.50, 590) | +0.1 (z +0.08, 629) | -0.9 (z -0.84, 426) |
| back from injury, split on | +1.7 (z +0.98, 1211) | +0.8 (z +0.70, 280) | +0.5 (z +0.76, 212) | +1.0 (z +1.42, 209) | -0.5 (z -0.68, 209) | -0.2 (z -0.42, 148) | +0.2 (z +0.47, 153) |
| not a returner, split on | -2.7 (z -0.76, 4471) | +0.4 (z +0.25, 698) | -1.7 (z -1.32, 812) | -1.7 (z -1.27, 765) | +1.1 (z +0.66, 787) | -0.9 (z -0.64, 858) | +0.2 (z +0.17, 551) |
| committee team, split on | +0.2 (z +0.08, 1559) | +0.3 (z +0.20, 356) | +0.2 (z +0.28, 261) | +1.0 (z +1.13, 246) | -0.6 (z -0.69, 271) | -0.1 (z -0.20, 243) | -0.6 (z -1.15, 182) |
| no committee, split on | -1.1 (z -0.33, 4123) | +0.9 (z +0.63, 622) | -1.5 (z -1.19, 763) | -1.8 (z -1.33, 728) | +1.2 (z +0.75, 725) | -1.0 (z -0.71, 763) | +1.0 (z +0.87, 522) |

### Fs3 -> Gs3
| Rows | Pooled 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| rookie, split on (4+ games) | -1.7 (z -1.21, 833) | -0.1 (z -0.11, 147) | -0.4 (z -0.84, 178) | +0.1 (z +0.13, 141) | -0.5 (z -1.03, 119) | -0.3 (z -0.56, 188) | -0.4 (z -0.72, 60) |
| not a rookie, split on | -0.1 (z -0.03, 4849) | -0.2 (z -0.11, 831) | -1.5 (z -0.95, 846) | -1.1 (z -0.76, 833) | +1.0 (z +0.55, 877) | -1.8 (z -1.23, 818) | +3.5 (z +2.70, 644) |
| rookie, any game | -1.4 (z -0.93, 1079) | +0.1 (z +0.10, 180) | -0.3 (z -0.58, 240) | +0.1 (z +0.26, 188) | -0.6 (z -1.12, 145) | -0.2 (z -0.34, 242) | -0.5 (z -0.79, 84) |
| not a rookie, any game | +0.7 (z +0.17, 6888) | +0.4 (z +0.24, 1190) | -1.7 (z -0.89, 1203) | -0.9 (z -0.58, 1178) | +0.8 (z +0.44, 1194) | -1.7 (z -1.10, 1138) | +3.9 (z +2.62, 985) |
| teammate out (vacated role), split on | +0.8 (z +0.26, 2389) | +1.7 (z +1.29, 392) | -1.2 (z -0.96, 440) | -1.2 (z -0.92, 415) | +0.2 (z +0.16, 377) | -0.6 (z -0.58, 449) | +1.9 (z +1.82, 316) |
| nobody out, split on | -2.6 (z -0.97, 3293) | -1.9 (z -1.55, 586) | -0.7 (z -0.69, 584) | +0.2 (z +0.19, 559) | +0.2 (z +0.18, 619) | -1.5 (z -1.30, 557) | +1.2 (z +1.28, 388) |
| depth-chart starter, split on | -1.5 (z -0.51, 2323) | +1.1 (z +0.94, 405) | -1.7 (z -1.24, 448) | -1.8 (z -1.40, 409) | +0.2 (z +0.16, 406) | -1.3 (z -1.09, 377) | +2.0 (z +2.79, 278) |
| not the starter, split on | -0.3 (z -0.10, 3359) | -1.3 (z -0.97, 573) | -0.2 (z -0.20, 576) | +0.8 (z +0.82, 565) | +0.2 (z +0.19, 590) | -0.8 (z -0.92, 629) | +1.1 (z +0.92, 426) |
| back from injury, split on | -0.1 (z -0.09, 1211) | -0.0 (z -0.05, 280) | +0.1 (z +0.16, 212) | +0.6 (z +0.86, 209) | -0.4 (z -0.54, 209) | -0.5 (z -1.08, 148) | +0.1 (z +0.23, 153) |
| not a returner, split on | -1.6 (z -0.44, 4471) | -0.2 (z -0.13, 698) | -2.0 (z -1.29, 812) | -1.6 (z -1.16, 765) | +0.9 (z +0.53, 787) | -1.6 (z -1.09, 858) | +2.9 (z +2.36, 551) |
| committee team, split on | -1.2 (z -0.63, 1559) | -0.7 (z -0.64, 356) | -0.3 (z -0.47, 261) | +0.3 (z +0.39, 246) | -0.2 (z -0.27, 271) | -0.3 (z -0.45, 243) | -0.0 (z -0.04, 182) |
| no committee, split on | -0.5 (z -0.15, 4123) | +0.4 (z +0.28, 622) | -1.6 (z -1.06, 763) | -1.4 (z -1.03, 728) | +0.7 (z +0.45, 725) | -1.8 (z -1.32, 763) | +3.1 (z +2.51, 522) |

### The volume number itself (his carries + targets), error gained by the split: mean a row (z, rows)
| Rows | Pooled 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| rookie, split on (4+ games) | +0.0121 (z +0.46, 833) | -0.0542 (z -0.80, 147) | -0.0305 (z -0.64, 178) | +0.1339 (z +2.33, 141) | -0.0058 (z -0.10, 119) | -0.0045 (z -0.08, 188) | +0.1020 (z +0.72, 60) |
| not a rookie, split on | +0.0647 (z +5.57, 4849) | +0.0248 (z +0.77, 831) | +0.0688 (z +2.32, 846) | +0.0679 (z +2.68, 833) | +0.0723 (z +2.90, 877) | +0.0994 (z +3.37, 818) | +0.0519 (z +1.89, 644) |

- **Rookies: a real but small effect, and not 2025's cause.** On rookies' rows with the split on, the miss grows on
  all four pairs (pooled z -1.45, -0.65, -2.27, -1.21; the same rows each time, so this is one finding, not four),
  and in five of six seasons on A->B. On the volume number, which no tree seed touches, the split gains nothing on
  rookies (+0.012, z +0.5) against +0.065 (z +5.6) on everyone else (difference about 2 SE). That makes sense: a
  rookie's role is still growing, so his season share lags his last four games. **But in 2025 on A->B rookies' rows
  lost 0.6 points and the other backs 2.7 (z -1.90).** More rookies explains a sixth of 2025.
- **Teammate out, starters, committees:** no steady sign across pairs and seeds. Nothing.

### 1.5 The point-in-time signal (registered as a diagnostic, not scored here)

Registered **before** any guarded score exists, `primary=False`, in `season_guard_20261225.jsonl`:
`signal_rookie_share_w6_fixed` and `signal_rookie_share_w6_walk`.

- **Reading (a live build has it):** the share of the season's graded RB rows through week w whose back is a rookie
  (`om_rookie`, drafted that season).
- **Rule:** once a season, at Week 6. If the reading is above the bar, RB's split is off for the rest of that
  season and on again next season. No results are read, only who is playing.
- **Bar, fixed variant:** the largest Week 6 reading of 2021-24 (0.130). Only 2025 and 2026 can fire.
- **Bar, walk-forward variant:** the largest Week 6 reading of the seasons before it.

| Rookie share of RB rows through week | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| 3 | 0.104 | 0.112 | 0.103 | 0.062 | 0.146 | 0.068 |
| 4 | 0.109 | 0.121 | 0.116 | 0.072 | 0.155 | 0.067 |
| 5 | 0.113 | 0.125 | 0.122 | 0.075 | 0.163 | 0.071 |
| 6 | 0.113 | 0.130 | 0.123 | 0.078 | 0.169 | 0.071 |
| 8 | 0.125 | 0.135 | 0.120 | 0.092 | 0.174 | 0.079 |
| 10 | 0.130 | 0.145 | 0.116 | 0.097 | 0.176 | 0.080 |
| 12 | 0.131 | 0.152 | 0.121 | 0.095 | 0.177 | 0.081 |
| 15 | 0.129 | 0.158 | 0.131 | 0.104 | 0.179 | 0.079 |
| bar, fixed from 2021-24 | 0.130 | 0.130 | 0.130 | 0.130 | 0.130 | 0.130 |
| fires (fixed bar; 2021-24 cannot) | - | - | - | - | FIRES | no |
| bar, walk-forward (largest earlier season) | - | 0.113 | 0.130 | 0.130 | 0.130 | 0.169 |
| fires (walk-forward) | - | FIRES | no | no | FIRES | no |

- The fixed bar fires in 2025 and not in 2026. Walk-forward fires in 2022 and 2025.
- **Honest weight:** found by looking at these six seasons, with the week-band and rookie-row totals already seen,
  so it is in-sample twice over and can only be a diagnostic. It cannot adopt this round. If section 2 shows it
  helping, the cleaner form is not a season switch but a row rule (a rookie keeps the window alone), tested as its
  own pre-registered idea on a rebuild.
- Values for the replay: `/tmp/claude-0/s/411218860976/scratchpad/seasonguard/signal_rookie_share.json`
  (`why.py signal` rewrites it from the cache).

### 1.6 For the next worker

- Cache: `/tmp/claude-0/s/411218860976/scratchpad/seasonguard/rb_frames.npz` (`frames.py` builds it in about 5
  seconds; `frames.py check` re-prints the table in under a second). 7,967 rows every arm grades. Fields: `season`,
  `week`, `pid`, `team`, `game`, `cluster`, `key`, `y`, `top` (F's top 24), `served_<ARM>` for A, B, F, G, Fs2, Gs2,
  Fs3, Gs3, `vol_<ARM>` (and the own model's share columns) for A, B, F, G, and `om_g`, `om_rookie`, `om_miss`,
  `om_back`, `om_shr`, `om_lead`, `om_yrs`, `committee`, `vacated`, `depth1`, `a_ret_on`, `a_ret_since`,
  `a_ret_missed`, `a_mate_out_csh`, `a_mate_out_tsh`, `p_games_s_n`, `implied`, `y_tgt`, `y_car`, `y_snap_sh`.
- `om_g` is his healthy games before the row (1 to 16). `vol_A` = `vol_F` and `vol_B` = `vol_G` (R4 does not touch it).
- The seed-noise placebo (F -> Fs2) already reads 2025 at z **+2.35** on the full season: expect the monitor to see
  season-to-date z beyond 2 from a reseed alone; the registered null false-alarm rate matters.
- A->B on seeds 2 and 3 does not exist; the grid's "four pairs" are A->B (seed 1) and F->G (seeds 1-3).

## 2. The trigger, back-tested

(next worker)

## 3. The general mechanism

(later worker)

## 4. What switching RB on needs

(later worker)
