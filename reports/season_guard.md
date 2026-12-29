# Season guard: switching a change off when a season turns out like the bad one

> Owner, 25 Dec 2026: "one season clearly worse must be a added as a sort of trigger when throughout a season we can
> see that this season eg: 2027 is the same as 2025 for the rb split. Because I believe the rb split must go on since
> only in one season it was different."

Research only: nothing live changes, no switch is touched. Pre-registration:
`reports/registry/season_guard_20261225.jsonl` (one primary, the performance monitor; everything else a diagnostic).
Scripts: `scripts/dev/seasonguard/frames.py` (the cached paired rows), `why.py`, `replay.py`, `size.py`.

## Summary (25 Dec 2026): what the owner needs

- **Miss size, RB split on today's build, three tree seeds:** 4.4472 -> 4.4476, 4.4468 -> 4.4472, 4.4470 -> 4.4471 (-0.009 / -0.008 / -0.002% of the error); a reseed alone moves it +0.009%.
- **Pick-right:** all pairs +0.08 / -0.01 / +0.02 points of a per cent; close pairs 54.37 -> 54.52, 54.50 -> 54.44, 54.39 -> 54.42%.
- **2025 is not clearly worse on the version that would go on** (z -0.14 / -0.63 / -1.15; weakest season 2022). The z -2.10 was the split alone on an older build, one seed: 3.6 points over 1,380 rows, mostly refit noise. Today's rules do not block RB.
- **The trigger** (season-to-date z below -2 after 6 graded weeks: off for the rest of that season) never fires on the candidate, so it costs 0. On the old bad pair it fires after 2025 Week 10 and saves 1.2 of 3.6 points; close pairs 54.58 -> 54.48% that season.
- **Its limits:** it sees a harm of about 3 fantasy points a season or more (0.05% of the error); a level change is switched off by chance in 1 season in 13.
- **RB on this week:** 91 RB rows move 0.035 points on average, largest 0.13, none 0.3+ (a reseed moves them as far).
- **Switching RB on needs** one tuple, FIELDS_VERSION 20, a fresh rebuild (about an hour of machine time; arm G cannot be reused) and a blend-train push on the owner's OK.
- **The guard as a build:** L in five small jobs; the paired numbers from a second RB arm in the Tuesday job, about 45 Actions minutes a month (estimate; 1,650 -> about 1,700 of 2,000).
- **Decision 1, RB's split:** on now (not blocked) / on only once the guard is built / stay off.
- **Decision 2, the guard:** automatic switch-off (L) / watch and tell, the owner says the word (M, section 3.9) / not now.
- **Decision 3, the paired numbers:** A a second arm in the weekly job (recommended) / B both numbers frozen at every build (needs A too) / C Base model only (not the served number).
- **Decision 4, the rule wording** "a season clearly worse blocks unless the change is under a season guard" (section 3.8): approve / leave the rule as it is (RB does not need it).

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

Every number below is printed by `python3 scripts/dev/seasonguard/replay.py all` (about 8 seconds from the cache;
`selftest` runs first). Scores were recorded with `replay.py record`, the primary first. "Points" are fantasy
points of miss summed over a season's RB rows (+ = less miss); a season has about 1,300 RB rows.

Two pooled z's appear in this report and both are right: section 1's tables pool the rows (F -> G seed 1: z -0.65),
section 2's pool the seasons the way `protocol.pooled` does for the verdict (the same pair: z -0.46). The points and
the MAE are the same either way.

**The registered primary (`monitor_z-2_N6_FG_seed1`): no fire on the candidate, no cost.** On F -> G, the pair that
would be switched on, the monitor never fires in 2021-26, so the guarded number is the always-on number and the
score is exactly 0. `protocol.verdict`: adopt False, no path (pooled gain 0, z 0; 6 of 6 seasons tied; no season
block; no rows after a fire, so nothing for the sound path to read). There is nothing to adopt as an accuracy gain.

The four plain answers:

- **Would it have caught 2025 where 2025 was bad (A -> B, the split without R4)? Yes, after week 10, with 8 graded
  weeks left.** It avoided 1.2 of that season's 3.6 points of extra miss (34%; 0.019% of the season's error; MAE
  4.6616 -> 4.6608). Most of the loss (weeks 7-12) was already booked when it fired. Pick-right went the other way:
  2025 close pairs 54.58% always on, 54.48% guarded (all pairs 59.93% -> 59.89%), because the split was picking
  close pairs better that season. It is a narrow catch: 2025's lowest season-to-date z was -2.46, so a cut of -2.5
  misses it.
- **How often does it fire falsely?** In the replay: 0 of the other 23 season-pairs. But the same arm on another
  tree seed (nothing changed at all) fired once in six seasons (2024, after week 12). By construction, a change
  that is truly level is switched off in **7.5% of seasons** (about 1 in 13; 38% at least once in six seasons),
  because up to 12 weekly looks multiply the 2.3% of one look.
- **Season totals, 2021-26, guarded v always on v always off.** A -> B: MAE 4.4476 / 4.4478 / 4.4471; in points
  against always off, -3.7 guarded and -5.0 always on. Pick-right all pairs 59.20 / 59.21 / 59.22%, close pairs
  54.27 / 54.28 / 54.31%. F -> G: guarded is always on on all three seeds (seed 1 MAE 4.4476 / 4.4476 / 4.4472;
  close pairs 54.52 / 54.52 / 54.37%).
- **Does the candidate pair F -> G ever fire? No, on any of the three seeds.** The lowest season-to-date z from the
  6th graded week on is -1.75 (2021, week 9, seed 1), -1.78 (2021, week 10, seed 2) and -1.67 (2025, week 13,
  seed 3).

### 2.0 The honest size

- The split's pooled effect on RB is about -0.006% of the error (-0.002% to -0.014% by pair): at most 5 fantasy
  points over 7,967 rows and six seasons.
- The two arms are nearly the same number, so the paired SE is small: a season's SE of the miss change is about
  0.03% of the error (0.0014 points a row, under 2 points a season).
- **What the monitor can see** (`monitor_power_curve`, sign-flip draws plus a true constant harm): it fires in half
  of seasons when the true harm is 0.05% of the error (about 3 points over the season), in 9 of 10 at 0.1%, and
  always from 0.25%. At 0.025% it fires in 23% of seasons against 7.5% when nothing is wrong.
- So it is a guard against a harm about ten times the split's pooled effect. Nothing that size has been measured on
  the candidate. The one season it catches (A -> B 2025, -0.056% of the error) sits right at its limit: with that
  season's own weekly effect as the truth it fires in 78% of bootstrap draws (median after week 9), and that
  season was chosen because it read worst, so 78% is flattering.
- The paired SE does not hold the refit noise. With nothing changed but the tree seed, season-to-date z ran from
  -2.38 to +2.67. A real monitor would see fires from that alone, on top of the 7.5%.
- The stakes are equally small both ways: a caught bad season saved 1.2 points, a false fire costs about as
  little (the placebo's false fire moved the season by +0.4 points).

### 2.0b What the diagnostics add

- **Settings (`monitor_grid_N_Z`).** At Z -2, N makes no difference from 4 to 8. Z decides everything: -1.5 catches
  2025 a week earlier (week 9) but at N 6 fires falsely in 4 of 23 other season-pairs and nets -1.4 points; -2.5 and -3 never
  fire at all; -2 is the only cut that catches 2025 with no false fire. The best cell on net points (N 3, Z -2,
  +2.4) is a grid edge and owes its lead to one fire after three graded weeks that happened to pay, so it is not an
  answer. The nested walk-forward pick leaves the registered cell only where that changes nothing, and scores the
  same as it (A -> B +1.2 points, z +0.97; F -> G 0 on all seeds).
- **Moved rows only (`monitor_targeted_rows`).** Worse: half the rows, so a noisier z. A -> B 2025 fires only after
  week 13 and saves 0.3 points.
- **Reversible (`monitor_reversible`).** The same as the registered form: after the fire 2025's z never came back
  above -1.
- **The rookie-share signal (`signal_rookie_share_w6_*`), in-sample.** It was found by looking at 2025 and at the
  season table, so 2025 (and 2022) are in-sample and this is not a test. On the replay it reads better than the
  monitor because it switches off four weeks earlier: fixed bar, A -> B +3.1 points (z +2.02), F -> G +0.6 / +1.1 /
  +2.0 on seeds 1 / 2 / 3; walk-forward bar (fires 2022 and 2025), +3.0 to +4.3 points on every pair (z +1.4 to
  +2.0), close pairs up 0.03 to 0.08 points of a percent. Six seasons, a bar drawn through them after seeing
  which two were worst: it cannot be read as evidence. If the owner wants it, it needs its own pre-registered
  confirmation (the row rule of section 1.5 on a rebuild, or 2027 as the first unseen season).

### 2.0c Recommendation

**Monitor as registered (N 6, Z -2, all rows, not reversible), as insurance, not as an accuracy gain.**

- It costs nothing on the candidate: no fire on F -> G on any seed, score exactly 0.
- It does what the owner asked on the one known-bad case: 2025 on A -> B is switched off after week 10.
- No other registered setting is better: Z -1.5 loses points to false fires, Z -2.5 never fires, N does not matter,
  moved-rows and reversible add nothing.
- Say it plainly on the page of record: `protocol.verdict` does not adopt it (it changed no number on the candidate),
  a level change will be switched off in about 1 season in 13 by the weekly looks alone, and both a catch and a
  false fire are worth 1 to 3 fantasy points over all RBs for a season. On the evidence the trigger neither helps
  nor hurts at the sizes measured; it earns its place only against a harm of 0.05% of the error or more.
- The rookie-share signal is not recommended now (in-sample).

### 2.1 The tables

### PRIMARY `monitor_z-2_N6_FG_seed1` (off F, on G, tree seed 1, Z -2.0, N 6)

- **Result: no fire on the candidate, no cost.** fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4472 / 4.4476 / 4.4476; pick-right all 59.38 / 59.46 / 59.46, close 54.37 / 54.52 / 54.52.
- protocol.verdict (guarded v always on, season_check, 2026 one season of six): adopt False, path None; pooled gain 0.0 (z 0.0); wins or ties 6 of 6; season block none; rows after a fire 0 (z n/a); sound-path reasons: ['no rows in the subset it targets']; registry: the registered primary.

#### Primary: F -> G seed 1, N 6, Z -2

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | none | none | 0 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Miss size (MAE), always off | 4.7621 | 4.3245 | 4.1142 | 4.3472 | 4.6625 | 4.4823 | 4.4472 |
| Miss size (MAE), always on | 4.7631 | 4.3263 | 4.1148 | 4.3478 | 4.6627 | 4.4798 | 4.4476 |
| Miss size (MAE), guarded | 4.7631 | 4.3263 | 4.1148 | 4.3478 | 4.6627 | 4.4798 | 4.4476 |
| Always on v always off, points (z) | -1.5 (-0.60) | -2.7 (-1.16) | -0.7 (-0.36) | -0.8 (-0.43) | -0.2 (-0.14) | +2.7 (+1.95) | -3.2 (-0.46) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.000 | +0.000 | +0.0000 |
| Guarded v always off, points (z) | -1.5 (-0.60) | -2.7 (-1.16) | -0.7 (-0.36) | -0.8 (-0.43) | -0.2 (-0.14) | +2.7 (+1.95) | -3.2 (-0.46) |
| Pick-right, all pairs % (off / on / guarded) | 60.20 / 60.20 / 60.20 | 58.68 / 58.58 / 58.58 | 55.69 / 55.86 / 55.86 | 58.23 / 58.57 / 58.57 | 59.89 / 59.87 / 59.87 | 64.49 / 64.62 / 64.62 | 59.38 / 59.46 / 59.46 |
| Pick-right, close pairs % (off / on / guarded) | 56.67 / 56.82 / 56.82 | 54.69 / 54.41 / 54.41 | 51.99 / 52.25 / 52.25 | 53.62 / 54.18 / 54.18 | 54.48 / 54.40 / 54.40 | 55.74 / 56.02 / 56.02 | 54.37 / 54.52 / 54.52 |
| Season-to-date z after week 7 | -1.13 | +0.20 | -0.40 | -0.42 | +0.12 | +0.27 |  |
| Season-to-date z after week 9 | -1.75 | -0.44 | -0.30 | +0.54 | -0.22 | +0.81 |  |
| Season-to-date z after week 11 | -0.65 | -0.79 | -0.18 | +0.05 | -0.68 | +1.11 |  |
| Season-to-date z after week 13 | -0.66 | -0.75 | -0.12 | -0.57 | -0.75 | +1.04 |  |
| Season-to-date z after week 15 | -0.51 | -1.11 | -0.02 | -0.15 | -0.58 | +1.95 |  |
| Season-to-date z, season end | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 |  |
| Lowest z from the 6th graded week (week) | -1.75 (9) | -1.16 (18) | -0.51 (17) | -0.57 (13) | -0.75 (13) | +0.27 (7) |  |

### Diagnostics (registered, never adoptable)

#### `monitor_z-2_N6_AB_seed1`: A->B seed 1, N 6, Z -2

- fires: 2025 after week 10; guarded v always on +1.2 points (+0.0034% of the error, z +0.97); MAE off / on / guarded 4.4471 / 4.4478 / 4.4476; pick-right all 59.22 / 59.21 / 59.20, close 54.31 / 54.28 / 54.27; 2025: fires after week 10, 8 graded weeks left; the season's loss with the split always on is 3.6 points, guarded 2.4, so +1.2 points (34% of it, +0.019% of the error) is avoided; false fires: none.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | week 10 (8 weeks off) | none | 1 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 688 | 0 | 688 |
| Miss size (MAE), always off | 4.7598 | 4.3240 | 4.1160 | 4.3513 | 4.6590 | 4.4823 | 4.4471 |
| Miss size (MAE), always on | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6616 | 4.4811 | 4.4478 |
| Miss size (MAE), guarded | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6608 | 4.4811 | 4.4476 |
| Always on v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -3.6 (-2.10) | +1.2 (+0.90) | -5.0 (-1.00) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +1.2 (+0.97) | +0.0 (+0.00) | +1.2 (+0.97) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.019 | +0.000 | +0.0034 |
| Guarded v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -2.4 (-2.01) | +1.2 (+0.90) | -3.7 (-0.76) |
| Pick-right, all pairs % (off / on / guarded) | 59.60 / 59.75 / 59.75 | 58.66 / 58.45 / 58.45 | 55.46 / 55.56 / 55.56 | 58.12 / 58.16 / 58.16 | 60.02 / 59.93 / 59.89 | 64.40 / 64.30 / 64.30 | 59.22 / 59.21 / 59.20 |
| Pick-right, close pairs % (off / on / guarded) | 55.97 / 56.26 / 56.26 | 54.76 / 54.32 / 54.32 | 52.09 / 52.25 / 52.25 | 53.73 / 53.64 / 53.64 | 54.46 / 54.58 / 54.48 | 55.78 / 55.52 / 55.52 | 54.31 / 54.28 / 54.27 |
| Season-to-date z after week 7 | +0.42 | +0.12 | -0.06 | +0.11 | -1.16 | +0.43 |  |
| Season-to-date z after week 9 | +0.30 | -0.79 | -0.66 | +1.43 | -1.67 | +0.96 |  |
| Season-to-date z after week 11 | -0.17 | -0.52 | -0.88 | +0.84 | -2.19 | +1.21 |  |
| Season-to-date z after week 13 | -0.17 | -0.43 | -1.13 | +0.16 | -2.46 | +1.22 |  |
| Season-to-date z after week 15 | +0.18 | -0.56 | -0.99 | +0.52 | -2.11 | +0.90 |  |
| Season-to-date z, season end | -0.16 | -0.64 | -0.93 | +0.37 | -2.10 | +0.90 |  |
| Lowest z from the 6th graded week (week) | -0.21 (14) | -0.79 (9) | -1.41 (14) | +0.11 (7) | -2.46 (13) | +0.43 (7) |  |

#### `monitor_z-2_N6_FG_seed2`: F->G seed 2, N 6, Z -2

- fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4468 / 4.4472 / 4.4472; pick-right all 59.32 / 59.31 / 59.31, close 54.50 / 54.44 / 54.44.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | none | none | 0 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Miss size (MAE), always off | 4.7624 | 4.3247 | 4.1135 | 4.3485 | 4.6606 | 4.4803 | 4.4468 |
| Miss size (MAE), always on | 4.7626 | 4.3269 | 4.1135 | 4.3480 | 4.6614 | 4.4794 | 4.4472 |
| Miss size (MAE), guarded | 4.7626 | 4.3269 | 4.1135 | 4.3480 | 4.6614 | 4.4794 | 4.4472 |
| Always on v always off, points (z) | -0.2 (-0.09) | -3.1 (-1.72) | +0.0 (+0.02) | +0.7 (+0.34) | -1.1 (-0.63) | +1.0 (+0.72) | -2.8 (-0.51) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.000 | +0.000 | +0.0000 |
| Guarded v always off, points (z) | -0.2 (-0.09) | -3.1 (-1.72) | +0.0 (+0.02) | +0.7 (+0.34) | -1.1 (-0.63) | +1.0 (+0.72) | -2.8 (-0.51) |
| Pick-right, all pairs % (off / on / guarded) | 60.05 / 60.16 / 60.16 | 58.94 / 58.66 / 58.66 | 55.33 / 55.35 / 55.35 | 58.23 / 58.53 / 58.53 | 60.10 / 59.97 / 59.97 | 64.10 / 64.00 / 64.00 | 59.32 / 59.31 / 59.31 |
| Pick-right, close pairs % (off / on / guarded) | 56.68 / 56.96 / 56.96 | 55.13 / 54.60 / 54.60 | 52.10 / 52.09 / 52.09 | 53.70 / 54.13 / 54.13 | 54.68 / 54.45 / 54.45 | 55.50 / 55.13 / 55.13 | 54.50 / 54.44 / 54.44 |
| Season-to-date z after week 7 | -1.09 | -0.66 | +0.95 | -0.47 | -0.36 | +2.16 |  |
| Season-to-date z after week 9 | -1.22 | -1.74 | +0.44 | +0.60 | -0.94 | +2.88 |  |
| Season-to-date z after week 11 | -0.21 | -1.53 | +0.43 | +0.29 | -1.36 | +2.28 |  |
| Season-to-date z after week 13 | -0.22 | -1.42 | +0.28 | -0.25 | -1.44 | +1.71 |  |
| Season-to-date z after week 15 | +0.01 | -1.38 | +0.40 | +0.26 | -1.37 | +0.72 |  |
| Season-to-date z, season end | -0.09 | -1.72 | +0.02 | +0.34 | -0.63 | +0.72 |  |
| Lowest z from the 6th graded week (week) | -1.78 (10) | -1.74 (9) | -0.49 (17) | -0.47 (7) | -1.44 (13) | +0.72 (15) |  |

#### `monitor_z-2_N6_FG_seed3`: F->G seed 3, N 6, Z -2

- fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4470 / 4.4471 / 4.4471; pick-right all 59.25 / 59.27 / 59.27, close 54.39 / 54.42 / 54.42.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | none | none | 0 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Miss size (MAE), always off | 4.7614 | 4.3249 | 4.1131 | 4.3484 | 4.6610 | 4.4827 | 4.4470 |
| Miss size (MAE), always on | 4.7611 | 4.3263 | 4.1137 | 4.3482 | 4.6624 | 4.4795 | 4.4471 |
| Miss size (MAE), guarded | 4.7611 | 4.3263 | 4.1137 | 4.3482 | 4.6624 | 4.4795 | 4.4471 |
| Always on v always off, points (z) | +0.5 (+0.25) | -2.0 (-1.04) | -0.8 (-0.46) | +0.2 (+0.12) | -2.0 (-1.15) | +3.4 (+2.18) | -0.7 (+0.09) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.000 | +0.000 | +0.0000 |
| Guarded v always off, points (z) | +0.5 (+0.25) | -2.0 (-1.04) | -0.8 (-0.46) | +0.2 (+0.12) | -2.0 (-1.15) | +3.4 (+2.18) | -0.7 (+0.09) |
| Pick-right, all pairs % (off / on / guarded) | 59.74 / 59.72 / 59.72 | 58.81 / 58.62 / 58.62 | 55.03 / 55.14 / 55.14 | 58.18 / 58.48 / 58.48 | 60.04 / 59.95 / 59.95 | 64.67 / 64.67 / 64.67 | 59.25 / 59.27 / 59.27 |
| Pick-right, close pairs % (off / on / guarded) | 56.52 / 56.56 / 56.56 | 54.79 / 54.40 / 54.40 | 51.86 / 52.00 / 52.00 | 53.69 / 54.09 / 54.09 | 54.43 / 54.46 / 54.46 | 56.07 / 56.02 / 56.02 | 54.39 / 54.42 / 54.42 |
| Season-to-date z after week 7 | +0.21 | +0.18 | -0.01 | -0.91 | -0.42 | +1.83 |  |
| Season-to-date z after week 9 | +0.24 | -0.90 | -0.33 | +0.35 | -0.84 | +2.51 |  |
| Season-to-date z after week 11 | +0.46 | -0.97 | -0.09 | +0.24 | -1.55 | +2.43 |  |
| Season-to-date z after week 13 | +0.05 | -0.97 | -0.34 | -0.43 | -1.67 | +1.86 |  |
| Season-to-date z after week 15 | +0.41 | -1.00 | -0.45 | +0.15 | -1.37 | +2.18 |  |
| Season-to-date z, season end | +0.25 | -1.04 | -0.46 | +0.12 | -1.15 | +2.18 |  |
| Lowest z from the 6th graded week (week) | -0.14 (12) | -1.04 (18) | -0.82 (17) | -0.91 (7) | -1.67 (13) | +1.83 (7) |  |

#### `monitor_targeted_rows`: A->B seed 1, z on rows whose volume number moved 0.05+ (50% of rows)

- fires: 2025 after week 13; guarded v always on +0.3 points (+0.0008% of the error, z +0.26); MAE off / on / guarded 4.4471 / 4.4478 / 4.4477; pick-right all 59.22 / 59.21 / 59.20, close 54.31 / 54.28 / 54.26.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | week 13 (5 weeks off) | none | 1 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 440 | 0 | 440 |
| Miss size (MAE), always off | 4.7598 | 4.3240 | 4.1160 | 4.3513 | 4.6590 | 4.4823 | 4.4471 |
| Miss size (MAE), always on | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6616 | 4.4811 | 4.4478 |
| Miss size (MAE), guarded | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6614 | 4.4811 | 4.4477 |
| Always on v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -3.6 (-2.10) | +1.2 (+0.90) | -5.0 (-1.00) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.3 (+0.26) | +0.0 (+0.00) | +0.3 (+0.26) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.004 | +0.000 | +0.0008 |
| Guarded v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -3.3 (-2.44) | +1.2 (+0.90) | -4.7 (-0.96) |
| Pick-right, all pairs % (off / on / guarded) | 59.60 / 59.75 / 59.75 | 58.66 / 58.45 / 58.45 | 55.46 / 55.56 / 55.56 | 58.12 / 58.16 / 58.16 | 60.02 / 59.93 / 59.87 | 64.40 / 64.30 / 64.30 | 59.22 / 59.21 / 59.20 |
| Pick-right, close pairs % (off / on / guarded) | 55.97 / 56.26 / 56.26 | 54.76 / 54.32 / 54.32 | 52.09 / 52.25 / 52.25 | 53.73 / 53.64 / 53.64 | 54.46 / 54.58 / 54.44 | 55.78 / 55.52 / 55.52 | 54.31 / 54.28 / 54.26 |
| Season-to-date z after week 7 | +1.48 | +0.44 | +1.23 | +0.79 | -1.05 | +1.82 |  |
| Season-to-date z after week 9 | +0.20 | -0.67 | -0.20 | +1.99 | -1.07 | +1.89 |  |
| Season-to-date z after week 11 | +0.13 | -0.65 | -0.36 | +1.13 | -1.92 | +0.89 |  |
| Season-to-date z after week 13 | -0.12 | -0.77 | -0.44 | +0.39 | -2.25 | +0.96 |  |
| Season-to-date z after week 15 | +0.47 | -0.90 | -0.42 | +0.82 | -1.74 | +0.70 |  |
| Season-to-date z, season end | +0.20 | -0.66 | -0.33 | +0.66 | -1.22 | +0.70 |  |
| Lowest z from the 6th graded week (week) | -0.12 (13) | -0.90 (15) | -0.96 (14) | +0.39 (13) | -2.25 (13) | +0.70 (15) |  |

- `monitor_targeted_rows`: F->G seed 1, z on rows whose volume number moved 0.05+ (50% of rows): fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4472 / 4.4476 / 4.4476; pick-right all 59.38 / 59.46 / 59.46, close 54.37 / 54.52 / 54.52. Same as always on: no table.

- `monitor_targeted_rows`: F->G seed 2, z on rows whose volume number moved 0.05+ (50% of rows): fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4468 / 4.4472 / 4.4472; pick-right all 59.32 / 59.31 / 59.31, close 54.50 / 54.44 / 54.44. Same as always on: no table.

- `monitor_targeted_rows`: F->G seed 3, z on rows whose volume number moved 0.05+ (50% of rows): fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4470 / 4.4471 / 4.4471; pick-right all 59.25 / 59.27 / 59.27, close 54.39 / 54.42 / 54.42. Same as always on: no table.

#### `monitor_reversible`: A->B seed 1, back on when season-to-date z is above -1

- fires: 2025 after week 10; guarded v always on +1.2 points (+0.0034% of the error, z +0.97); MAE off / on / guarded 4.4471 / 4.4478 / 4.4476; pick-right all 59.22 / 59.21 / 59.20, close 54.31 / 54.28 / 54.27.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | week 10 (8 weeks off) | none | 1 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 688 | 0 | 688 |
| Miss size (MAE), always off | 4.7598 | 4.3240 | 4.1160 | 4.3513 | 4.6590 | 4.4823 | 4.4471 |
| Miss size (MAE), always on | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6616 | 4.4811 | 4.4478 |
| Miss size (MAE), guarded | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6608 | 4.4811 | 4.4476 |
| Always on v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -3.6 (-2.10) | +1.2 (+0.90) | -5.0 (-1.00) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +1.2 (+0.97) | +0.0 (+0.00) | +1.2 (+0.97) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.019 | +0.000 | +0.0034 |
| Guarded v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -2.4 (-2.01) | +1.2 (+0.90) | -3.7 (-0.76) |
| Pick-right, all pairs % (off / on / guarded) | 59.60 / 59.75 / 59.75 | 58.66 / 58.45 / 58.45 | 55.46 / 55.56 / 55.56 | 58.12 / 58.16 / 58.16 | 60.02 / 59.93 / 59.89 | 64.40 / 64.30 / 64.30 | 59.22 / 59.21 / 59.20 |
| Pick-right, close pairs % (off / on / guarded) | 55.97 / 56.26 / 56.26 | 54.76 / 54.32 / 54.32 | 52.09 / 52.25 / 52.25 | 53.73 / 53.64 / 53.64 | 54.46 / 54.58 / 54.48 | 55.78 / 55.52 / 55.52 | 54.31 / 54.28 / 54.27 |
| Season-to-date z after week 7 | +0.42 | +0.12 | -0.06 | +0.11 | -1.16 | +0.43 |  |
| Season-to-date z after week 9 | +0.30 | -0.79 | -0.66 | +1.43 | -1.67 | +0.96 |  |
| Season-to-date z after week 11 | -0.17 | -0.52 | -0.88 | +0.84 | -2.19 | +1.21 |  |
| Season-to-date z after week 13 | -0.17 | -0.43 | -1.13 | +0.16 | -2.46 | +1.22 |  |
| Season-to-date z after week 15 | +0.18 | -0.56 | -0.99 | +0.52 | -2.11 | +0.90 |  |
| Season-to-date z, season end | -0.16 | -0.64 | -0.93 | +0.37 | -2.10 | +0.90 |  |
| Lowest z from the 6th graded week (week) | -0.21 (14) | -0.79 (9) | -1.41 (14) | +0.11 (7) | -2.46 (13) | +0.43 (7) |  |

- `monitor_reversible`: F->G seed 1, back on when season-to-date z is above -1: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4472 / 4.4476 / 4.4476; pick-right all 59.38 / 59.46 / 59.46, close 54.37 / 54.52 / 54.52. Same as always on: no table.

- `monitor_reversible`: F->G seed 2, back on when season-to-date z is above -1: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4468 / 4.4472 / 4.4472; pick-right all 59.32 / 59.31 / 59.31, close 54.50 / 54.44 / 54.44. Same as always on: no table.

- `monitor_reversible`: F->G seed 3, back on when season-to-date z is above -1: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4470 / 4.4471 / 4.4471; pick-right all 59.25 / 59.27 / 59.27, close 54.39 / 54.42 / 54.42. Same as always on: no table.

#### `seed_noise_placebo`: F seed 1 v F seed 2 (no change at all), N 6, Z -2

- Any fire here is false. fires: 2024 after week 12; guarded v always on +0.4 points (+0.0012% of the error, z +0.51); MAE off / on / guarded 4.4472 / 4.4468 / 4.4468; pick-right all 59.38 / 59.48 / 59.47, close 54.37 / 54.60 / 54.57.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | week 12 (6 weeks off) | none | none | 1 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 509 | 0 | 0 | 509 |
| Miss size (MAE), always off | 4.7621 | 4.3245 | 4.1142 | 4.3472 | 4.6625 | 4.4823 | 4.4472 |
| Miss size (MAE), always on | 4.7624 | 4.3247 | 4.1135 | 4.3485 | 4.6606 | 4.4803 | 4.4468 |
| Miss size (MAE), guarded | 4.7624 | 4.3247 | 4.1135 | 4.3482 | 4.6606 | 4.4803 | 4.4468 |
| Always on v always off, points (z) | -0.5 (-0.21) | -0.4 (-0.23) | +1.0 (+0.68) | -1.8 (-1.73) | +2.6 (+2.35) | +2.2 (+1.77) | +3.1 (+0.96) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.4 (+0.51) | +0.0 (+0.00) | +0.0 (+0.00) | +0.4 (+0.51) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.007 | +0.000 | +0.000 | +0.0012 |
| Guarded v always off, points (z) | -0.5 (-0.21) | -0.4 (-0.23) | +1.0 (+0.68) | -1.4 (-2.14) | +2.6 (+2.35) | +2.2 (+1.77) | +3.6 (+1.11) |
| Pick-right, all pairs % (off / on / guarded) | 60.20 / 60.18 / 60.18 | 58.68 / 58.94 / 58.94 | 55.69 / 55.88 / 55.88 | 58.23 / 58.23 / 58.18 | 59.89 / 59.95 / 59.95 | 64.49 / 64.57 / 64.57 | 59.38 / 59.48 / 59.47 |
| Pick-right, close pairs % (off / on / guarded) | 56.67 / 56.73 / 56.73 | 54.69 / 55.13 / 55.13 | 51.99 / 52.46 / 52.46 | 53.62 / 53.70 / 53.58 | 54.48 / 54.60 / 54.60 | 55.74 / 55.84 / 55.84 | 54.37 / 54.60 / 54.57 |
| Season-to-date z after week 7 | -0.82 | +0.36 | +0.42 | -0.53 | +1.98 | -0.02 |  |
| Season-to-date z after week 9 | -1.15 | +0.56 | +0.71 | -0.88 | +2.35 | -0.56 |  |
| Season-to-date z after week 11 | +0.09 | +0.32 | +0.54 | -1.36 | +2.67 | -0.06 |  |
| Season-to-date z after week 13 | +0.07 | +0.44 | +0.75 | -2.38 | +2.22 | +0.62 |  |
| Season-to-date z after week 15 | -0.09 | -0.00 | +0.68 | -2.15 | +2.42 | +1.77 |  |
| Season-to-date z, season end | -0.21 | -0.23 | +0.68 | -1.73 | +2.35 | +1.77 |  |
| Lowest z from the 6th graded week (week) | -1.24 (8) | -0.23 (18) | +0.42 (7) | -2.38 (13) | +1.98 (7) | -0.92 (8) |  |
- Season-to-date z from the 6th graded week ranges -2.38 (2024 week 13) to +2.67 (2025 week 11) with nothing changed but the tree seed.

#### `monitor_grid_N_Z`: N x Z on the four pairs

Each cell: fire seasons (week), then guarded v always on in points over 2021-26 (+ = less miss).

**A->B seed 1**

| N \ Z | -1.5 | -2 | -2.5 | -3 |
|---|---|---|---|---|
| 3 | 2025 (9): +1.7 | 2025 (10): +1.2 | none: +0.0 | none: +0.0 |
| 4 | 2025 (9): +1.7 | 2025 (10): +1.2 | none: +0.0 | none: +0.0 |
| 5 | 2025 (9): +1.7 | 2025 (10): +1.2 | none: +0.0 | none: +0.0 |
| 6 | 2025 (9): +1.7 | 2025 (10): +1.2 | none: +0.0 | none: +0.0 |
| 8 | 2025 (9): +1.7 | 2025 (10): +1.2 | none: +0.0 | none: +0.0 |
| 10 | 2025 (11): +0.9 | 2025 (11): +0.9 | none: +0.0 | none: +0.0 |

**F->G seed 1**

| N \ Z | -1.5 | -2 | -2.5 | -3 |
|---|---|---|---|---|
| 3 | 2021 (9), 2022 (4), 2026 (5): -4.3 | none: +0.0 | none: +0.0 | none: +0.0 |
| 4 | 2021 (9), 2026 (5): -5.0 | none: +0.0 | none: +0.0 | none: +0.0 |
| 5 | 2021 (9): -1.3 | none: +0.0 | none: +0.0 | none: +0.0 |
| 6 | 2021 (9): -1.3 | none: +0.0 | none: +0.0 | none: +0.0 |
| 8 | 2021 (9): -1.3 | none: +0.0 | none: +0.0 | none: +0.0 |
| 10 | none: +0.0 | none: +0.0 | none: +0.0 | none: +0.0 |

**F->G seed 2**

| N \ Z | -1.5 | -2 | -2.5 | -3 |
|---|---|---|---|---|
| 3 | 2021 (4), 2022 (4): -0.2 | 2022 (4): +1.2 | none: +0.0 | none: +0.0 |
| 4 | 2021 (10), 2022 (5): -1.3 | none: +0.0 | none: +0.0 | none: +0.0 |
| 5 | 2021 (10), 2022 (9): -1.9 | none: +0.0 | none: +0.0 | none: +0.0 |
| 6 | 2021 (10), 2022 (9): -1.9 | none: +0.0 | none: +0.0 | none: +0.0 |
| 8 | 2021 (10), 2022 (9): -1.9 | none: +0.0 | none: +0.0 | none: +0.0 |
| 10 | 2022 (11): +0.9 | none: +0.0 | none: +0.0 | none: +0.0 |

**F->G seed 3**

| N \ Z | -1.5 | -2 | -2.5 | -3 |
|---|---|---|---|---|
| 3 | 2024 (4), 2025 (11): -1.0 | none: +0.0 | none: +0.0 | none: +0.0 |
| 4 | 2025 (11): +0.0 | none: +0.0 | none: +0.0 | none: +0.0 |
| 5 | 2025 (11): +0.0 | none: +0.0 | none: +0.0 | none: +0.0 |
| 6 | 2025 (11): +0.0 | none: +0.0 | none: +0.0 | none: +0.0 |
| 8 | 2025 (11): +0.0 | none: +0.0 | none: +0.0 | none: +0.0 |
| 10 | 2025 (11): +0.0 | none: +0.0 | none: +0.0 | none: +0.0 |

**Catches and false fires by cell** (catch = A->B 2025 fires; false = any other season-pair of the four pairs, 23 in all; net = points over the four pairs)

| N \ Z | -1.5 | -2 | -2.5 | -3 |
|---|---|---|---|---|
| 3 | week 9; 7 false; -3.8 | week 10; 1 false; +2.4 | missed; 0 false; +0.0 | missed; 0 false; +0.0 |
| 4 | week 9; 5 false; -4.6 | week 10; 0 false; +1.2 | missed; 0 false; +0.0 | missed; 0 false; +0.0 |
| 5 | week 9; 4 false; -1.4 | week 10; 0 false; +1.2 | missed; 0 false; +0.0 | missed; 0 false; +0.0 |
| 6 | week 9; 4 false; -1.4 | week 10; 0 false; +1.2 | missed; 0 false; +0.0 | missed; 0 false; +0.0 |
| 8 | week 9; 4 false; -1.4 | week 10; 0 false; +1.2 | missed; 0 false; +0.0 | missed; 0 false; +0.0 |
| 10 | week 11; 2 false; +1.8 | week 11; 0 false; +0.9 | missed; 0 false; +0.0 | missed; 0 false; +0.0 |

- Best cell on net points: N 3, Z -2 (+2.4 points over four pairs and six seasons), a grid edge, so not an answer: the grid would have to be extended.

**Nested walk-forward pick** (each season scored at the cell best on the seasons before it by mean season gain in MAE; 2021 and ties take the registered cell N 6 / Z -2, then the nearest cell to it)

| Pair | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 points (z) |
|---|---|---|---|---|---|---|---|
| A->B seed 1 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +1.2 | N 6 Z -1.5: +0.0 | +1.2 (+0.97) |
| F->G seed 1 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | +0.0 (+0.00) |
| F->G seed 2 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 3 Z -2: +0.0 | N 3 Z -2: +0.0 | N 3 Z -2: +0.0 | N 3 Z -2: +0.0 | +0.0 (+0.00) |
| F->G seed 3 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -2: +0.0 | N 6 Z -1.5: +0.0 | +0.0 (+0.00) |

#### `monitor_null_false_alarm`: the false-alarm rate the weekly looks carry by construction

2000 draws per season-pair, each team-game's d sign-flipped at random (numpy seed 20261225): the change is level by construction. Share of draws in which the N 6 / Z -2 monitor switches it off that season, %.

| Pair | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | mean |
|---|---|---|---|---|---|---|---|
| A->B seed 1 | 6.0 | 8.3 | 7.8 | 9.2 | 7.0 | 6.5 | 7.5 |
| F->G seed 1 | 6.8 | 5.6 | 8.2 | 9.0 | 7.5 | 7.2 | 7.4 |
| F->G seed 2 | 7.3 | 6.6 | 8.9 | 9.0 | 7.0 | 7.6 | 7.8 |
| F->G seed 3 | 5.9 | 6.5 | 8.2 | 9.0 | 8.9 | 6.9 | 7.6 |

- One look at the season's end at z < -2 is wrong 2.3% of the time on these draws (2.3% in theory). The weekly looks from the 6th graded week make it **7.5% a season**: a level change is switched off in about 1 season in 13, and in 38% of six-season stretches at least once.

By grid cell, mean over the 24 season-pairs, % of level seasons switched off:

| N \ Z | -1.5 | -2 | -2.5 | -3 |
|---|---|---|---|---|
| 3 | 22.5 | 9.7 | 3.4 | 1.0 |
| 4 | 20.8 | 8.8 | 3.1 | 0.9 |
| 5 | 19.4 | 8.1 | 2.8 | 0.8 |
| 6 | 18.2 | 7.5 | 2.6 | 0.7 |
| 8 | 15.7 | 6.3 | 2.1 | 0.6 |
| 10 | 13.3 | 5.2 | 1.7 | 0.5 |

**Power.** If 2025's A->B weekly effect is the truth (2000 draws, team-games resampled with replacement within each week): the N 6 / Z -2 monitor fires in **78%** of draws, median after week 9 (9 graded weeks left). The season-end z is below -2 in 56% of draws.

| N \ Z | -1.5 | -2 | -2.5 | -3 |
|---|---|---|---|---|
| 3 | 92% (week 9) | 78% (week 9) | 60% (week 10) | 40% (week 11) |
| 4 | 92% (week 9) | 78% (week 9) | 60% (week 10) | 40% (week 11) |
| 5 | 92% (week 9) | 78% (week 9) | 60% (week 10) | 40% (week 11) |
| 6 | 92% (week 9) | 78% (week 9) | 60% (week 10) | 40% (week 11) |
| 8 | 91% (week 9) | 78% (week 10) | 60% (week 10) | 40% (week 11) |
| 10 | 91% (week 11) | 77% (week 11) | 59% (week 11) | 39% (week 11) |

#### `monitor_power_curve`: what size of harm the monitor can see

Sign-flip draws as above plus a true extra miss of X% of the error on every row of the season; share of seasons in which the N 6 / Z -2 monitor fires, mean of six seasons (median fire week).

The registered sizes are 0, 0.1, 0.25, 0.5, 1, 2, 3; 0.025, 0.05, 0.075 were added after the first run, because every registered size above 0 already fired in about nine seasons of ten.

| Pair | season SE of the miss change, % of the error | 0% | 0.025% | 0.05% | 0.075% | 0.1% | 0.25% | 0.5% | 1% | 2% | 3% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A->B seed 1 | 0.030 | 8% (9) | 24% (10) | 51% (9) | 79% (8) | 94% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) |
| F->G seed 1 | 0.033 | 8% (9) | 22% (9) | 45% (9) | 71% (9) | 88% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) |
| F->G seed 2 | 0.030 | 7% (9) | 24% (9) | 52% (9) | 80% (8) | 94% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) |
| F->G seed 3 | 0.031 | 8% (9) | 23% (10) | 52% (9) | 78% (8) | 94% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) | 100% (7) |

#### The rookie-share signal (`signal_rookie_share_w6_fixed`, `signal_rookie_share_w6_walk`)

Found by looking at 2025, so 2025 is in-sample: these two cannot be read as a test of 2025. Off from the week after week 6 in a season that fires; no performance is read.

R(s, 6): 2021 0.113, 2022 0.130, 2023 0.123, 2024 0.078, 2025 0.169, 2026 0.071; fixed bar 0.130; fires fixed [2025], walk-forward [2022, 2025].

#### `signal_rookie_share_w6_fixed`: A->B seed 1

- fires: 2025 after week 6; guarded v always on +3.1 points (+0.0086% of the error, z +2.02); MAE off / on / guarded 4.4471 / 4.4478 / 4.4474; pick-right all 59.22 / 59.21 / 59.23, close 54.31 / 54.28 / 54.29.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | week 6 (12 weeks off) | none | 1 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 995 | 0 | 995 |
| Miss size (MAE), always off | 4.7598 | 4.3240 | 4.1160 | 4.3513 | 4.6590 | 4.4823 | 4.4471 |
| Miss size (MAE), always on | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6616 | 4.4811 | 4.4478 |
| Miss size (MAE), guarded | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6594 | 4.4811 | 4.4474 |
| Always on v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -3.6 (-2.10) | +1.2 (+0.90) | -5.0 (-1.00) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +3.1 (+2.02) | +0.0 (+0.00) | +3.1 (+2.02) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.047 | +0.000 | +0.0086 |
| Guarded v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -0.5 (-0.66) | +1.2 (+0.90) | -1.9 (-0.35) |
| Pick-right, all pairs % (off / on / guarded) | 59.60 / 59.75 / 59.75 | 58.66 / 58.45 / 58.45 | 55.46 / 55.56 / 55.56 | 58.12 / 58.16 / 58.16 | 60.02 / 59.93 / 60.04 | 64.40 / 64.30 / 64.30 | 59.22 / 59.21 / 59.23 |
| Pick-right, close pairs % (off / on / guarded) | 55.97 / 56.26 / 56.26 | 54.76 / 54.32 / 54.32 | 52.09 / 52.25 / 52.25 | 53.73 / 53.64 / 53.64 | 54.46 / 54.58 / 54.64 | 55.78 / 55.52 / 55.52 | 54.31 / 54.28 / 54.29 |
| Season-to-date z after week 7 | +0.42 | +0.12 | -0.06 | +0.11 | -1.16 | +0.43 |  |
| Season-to-date z after week 9 | +0.30 | -0.79 | -0.66 | +1.43 | -1.67 | +0.96 |  |
| Season-to-date z after week 11 | -0.17 | -0.52 | -0.88 | +0.84 | -2.19 | +1.21 |  |
| Season-to-date z after week 13 | -0.17 | -0.43 | -1.13 | +0.16 | -2.46 | +1.22 |  |
| Season-to-date z after week 15 | +0.18 | -0.56 | -0.99 | +0.52 | -2.11 | +0.90 |  |
| Season-to-date z, season end | -0.16 | -0.64 | -0.93 | +0.37 | -2.10 | +0.90 |  |
| Lowest z from the 6th graded week (week) | -0.21 (14) | -0.79 (9) | -1.41 (14) | +0.11 (7) | -2.46 (13) | +0.43 (7) |  |

#### `signal_rookie_share_w6_fixed`: F->G seed 1

- fires: 2025 after week 6; guarded v always on +0.6 points (+0.0016% of the error, z +0.38); MAE off / on / guarded 4.4472 / 4.4476 / 4.4475; pick-right all 59.38 / 59.46 / 59.47, close 54.37 / 54.52 / 54.52.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | none | none | none | week 6 (12 weeks off) | none | 1 of 6 seasons |
| Rows served by the off arm | 0 | 0 | 0 | 0 | 995 | 0 | 995 |
| Miss size (MAE), always off | 4.7621 | 4.3245 | 4.1142 | 4.3472 | 4.6625 | 4.4823 | 4.4472 |
| Miss size (MAE), always on | 4.7631 | 4.3263 | 4.1148 | 4.3478 | 4.6627 | 4.4798 | 4.4476 |
| Miss size (MAE), guarded | 4.7631 | 4.3263 | 4.1148 | 4.3478 | 4.6623 | 4.4798 | 4.4475 |
| Always on v always off, points (z) | -1.5 (-0.60) | -2.7 (-1.16) | -0.7 (-0.36) | -0.8 (-0.43) | -0.2 (-0.14) | +2.7 (+1.95) | -3.2 (-0.46) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.0 (+0.00) | +0.6 (+0.38) | +0.0 (+0.00) | +0.6 (+0.38) |
| Guarded v always on, % of the error | +0.000 | +0.000 | +0.000 | +0.000 | +0.009 | +0.000 | +0.0016 |
| Guarded v always off, points (z) | -1.5 (-0.60) | -2.7 (-1.16) | -0.7 (-0.36) | -0.8 (-0.43) | +0.3 (+0.36) | +2.7 (+1.95) | -2.6 (-0.36) |
| Pick-right, all pairs % (off / on / guarded) | 60.20 / 60.20 / 60.20 | 58.68 / 58.58 / 58.58 | 55.69 / 55.86 / 55.86 | 58.23 / 58.57 / 58.57 | 59.89 / 59.87 / 59.89 | 64.49 / 64.62 / 64.62 | 59.38 / 59.46 / 59.47 |
| Pick-right, close pairs % (off / on / guarded) | 56.67 / 56.82 / 56.82 | 54.69 / 54.41 / 54.41 | 51.99 / 52.25 / 52.25 | 53.62 / 54.18 / 54.18 | 54.48 / 54.40 / 54.42 | 55.74 / 56.02 / 56.02 | 54.37 / 54.52 / 54.52 |
| Season-to-date z after week 7 | -1.13 | +0.20 | -0.40 | -0.42 | +0.12 | +0.27 |  |
| Season-to-date z after week 9 | -1.75 | -0.44 | -0.30 | +0.54 | -0.22 | +0.81 |  |
| Season-to-date z after week 11 | -0.65 | -0.79 | -0.18 | +0.05 | -0.68 | +1.11 |  |
| Season-to-date z after week 13 | -0.66 | -0.75 | -0.12 | -0.57 | -0.75 | +1.04 |  |
| Season-to-date z after week 15 | -0.51 | -1.11 | -0.02 | -0.15 | -0.58 | +1.95 |  |
| Season-to-date z, season end | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 |  |
| Lowest z from the 6th graded week (week) | -1.75 (9) | -1.16 (18) | -0.51 (17) | -0.57 (13) | -0.75 (13) | +0.27 (7) |  |

- `signal_rookie_share_w6_fixed`: F->G seed 2: fires: 2025 after week 6; guarded v always on +1.1 points (+0.0031% of the error, z +0.72); MAE off / on / guarded 4.4468 / 4.4472 / 4.4470; pick-right all 59.32 / 59.31 / 59.33, close 54.50 / 54.44 / 54.48.

- `signal_rookie_share_w6_fixed`: F->G seed 3: fires: 2025 after week 6; guarded v always on +2.0 points (+0.0057% of the error, z +1.32); MAE off / on / guarded 4.4470 / 4.4471 / 4.4468; pick-right all 59.25 / 59.27 / 59.29, close 54.39 / 54.42 / 54.43.

#### `signal_rookie_share_w6_walk`: A->B seed 1

- fires: 2022 after week 6, 2025 after week 6; guarded v always on +4.2 points (+0.0119% of the error, z +2.01); MAE off / on / guarded 4.4471 / 4.4478 / 4.4472; pick-right all 59.22 / 59.21 / 59.26, close 54.31 / 54.28 / 54.35.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | week 6 (12 weeks off) | none | none | week 6 (12 weeks off) | none | 2 of 6 seasons |
| Rows served by the off arm | 0 | 1034 | 0 | 0 | 995 | 0 | 2029 |
| Miss size (MAE), always off | 4.7598 | 4.3240 | 4.1160 | 4.3513 | 4.6590 | 4.4823 | 4.4471 |
| Miss size (MAE), always on | 4.7600 | 4.3247 | 4.1174 | 4.3507 | 4.6616 | 4.4811 | 4.4478 |
| Miss size (MAE), guarded | 4.7600 | 4.3240 | 4.1174 | 4.3507 | 4.6594 | 4.4811 | 4.4472 |
| Always on v always off, points (z) | -0.3 (-0.16) | -1.1 (-0.64) | -1.9 (-0.93) | +0.7 (+0.37) | -3.6 (-2.10) | +1.2 (+0.90) | -5.0 (-1.00) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +1.1 (+0.78) | +0.0 (+0.00) | +0.0 (+0.00) | +3.1 (+2.02) | +0.0 (+0.00) | +4.2 (+2.01) |
| Guarded v always on, % of the error | +0.000 | +0.018 | +0.000 | +0.000 | +0.047 | +0.000 | +0.0119 |
| Guarded v always off, points (z) | -0.3 (-0.16) | +0.0 (+0.03) | -1.9 (-0.93) | +0.7 (+0.37) | -0.5 (-0.66) | +1.2 (+0.90) | -0.8 (-0.10) |
| Pick-right, all pairs % (off / on / guarded) | 59.60 / 59.75 / 59.75 | 58.66 / 58.45 / 58.66 | 55.46 / 55.56 / 55.56 | 58.12 / 58.16 / 58.16 | 60.02 / 59.93 / 60.04 | 64.40 / 64.30 / 64.30 | 59.22 / 59.21 / 59.26 |
| Pick-right, close pairs % (off / on / guarded) | 55.97 / 56.26 / 56.26 | 54.76 / 54.32 / 54.66 | 52.09 / 52.25 / 52.25 | 53.73 / 53.64 / 53.64 | 54.46 / 54.58 / 54.64 | 55.78 / 55.52 / 55.52 | 54.31 / 54.28 / 54.35 |
| Season-to-date z after week 7 | +0.42 | +0.12 | -0.06 | +0.11 | -1.16 | +0.43 |  |
| Season-to-date z after week 9 | +0.30 | -0.79 | -0.66 | +1.43 | -1.67 | +0.96 |  |
| Season-to-date z after week 11 | -0.17 | -0.52 | -0.88 | +0.84 | -2.19 | +1.21 |  |
| Season-to-date z after week 13 | -0.17 | -0.43 | -1.13 | +0.16 | -2.46 | +1.22 |  |
| Season-to-date z after week 15 | +0.18 | -0.56 | -0.99 | +0.52 | -2.11 | +0.90 |  |
| Season-to-date z, season end | -0.16 | -0.64 | -0.93 | +0.37 | -2.10 | +0.90 |  |
| Lowest z from the 6th graded week (week) | -0.21 (14) | -0.79 (9) | -1.41 (14) | +0.11 (7) | -2.46 (13) | +0.43 (7) |  |

#### `signal_rookie_share_w6_walk`: F->G seed 1

- fires: 2022 after week 6, 2025 after week 6; guarded v always on +3.0 points (+0.0085% of the error, z +1.38); MAE off / on / guarded 4.4472 / 4.4476 / 4.4472; pick-right all 59.38 / 59.46 / 59.49, close 54.37 / 54.52 / 54.55.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Fires after | none | week 6 (12 weeks off) | none | none | week 6 (12 weeks off) | none | 2 of 6 seasons |
| Rows served by the off arm | 0 | 1034 | 0 | 0 | 995 | 0 | 2029 |
| Miss size (MAE), always off | 4.7621 | 4.3245 | 4.1142 | 4.3472 | 4.6625 | 4.4823 | 4.4472 |
| Miss size (MAE), always on | 4.7631 | 4.3263 | 4.1148 | 4.3478 | 4.6627 | 4.4798 | 4.4476 |
| Miss size (MAE), guarded | 4.7631 | 4.3246 | 4.1148 | 4.3478 | 4.6623 | 4.4798 | 4.4472 |
| Always on v always off, points (z) | -1.5 (-0.60) | -2.7 (-1.16) | -0.7 (-0.36) | -0.8 (-0.43) | -0.2 (-0.14) | +2.7 (+1.95) | -3.2 (-0.46) |
| Guarded v always on, points (z) | +0.0 (+0.00) | +2.5 (+1.58) | +0.0 (+0.00) | +0.0 (+0.00) | +0.6 (+0.38) | +0.0 (+0.00) | +3.0 (+1.38) |
| Guarded v always on, % of the error | +0.000 | +0.039 | +0.000 | +0.000 | +0.009 | +0.000 | +0.0085 |
| Guarded v always off, points (z) | -1.5 (-0.60) | -0.2 (-0.12) | -0.7 (-0.36) | -0.8 (-0.43) | +0.3 (+0.36) | +2.7 (+1.95) | -0.1 (+0.14) |
| Pick-right, all pairs % (off / on / guarded) | 60.20 / 60.20 / 60.20 | 58.68 / 58.58 / 58.68 | 55.69 / 55.86 / 55.86 | 58.23 / 58.57 / 58.57 | 59.89 / 59.87 / 59.89 | 64.49 / 64.62 / 64.62 | 59.38 / 59.46 / 59.49 |
| Pick-right, close pairs % (off / on / guarded) | 56.67 / 56.82 / 56.82 | 54.69 / 54.41 / 54.57 | 51.99 / 52.25 / 52.25 | 53.62 / 54.18 / 54.18 | 54.48 / 54.40 / 54.42 | 55.74 / 56.02 / 56.02 | 54.37 / 54.52 / 54.55 |
| Season-to-date z after week 7 | -1.13 | +0.20 | -0.40 | -0.42 | +0.12 | +0.27 |  |
| Season-to-date z after week 9 | -1.75 | -0.44 | -0.30 | +0.54 | -0.22 | +0.81 |  |
| Season-to-date z after week 11 | -0.65 | -0.79 | -0.18 | +0.05 | -0.68 | +1.11 |  |
| Season-to-date z after week 13 | -0.66 | -0.75 | -0.12 | -0.57 | -0.75 | +1.04 |  |
| Season-to-date z after week 15 | -0.51 | -1.11 | -0.02 | -0.15 | -0.58 | +1.95 |  |
| Season-to-date z, season end | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 |  |
| Lowest z from the 6th graded week (week) | -1.75 (9) | -1.16 (18) | -0.51 (17) | -0.57 (13) | -0.75 (13) | +0.27 (7) |  |

- `signal_rookie_share_w6_walk`: F->G seed 2: fires: 2022 after week 6, 2025 after week 6; guarded v always on +3.1 points (+0.0088% of the error, z +1.50); MAE off / on / guarded 4.4468 / 4.4472 / 4.4468; pick-right all 59.32 / 59.31 / 59.35, close 54.50 / 54.44 / 54.52.

- `signal_rookie_share_w6_walk`: F->G seed 3: fires: 2022 after week 6, 2025 after week 6; guarded v always on +4.3 points (+0.0122% of the error, z +1.94); MAE off / on / guarded 4.4470 / 4.4471 / 4.4465; pick-right all 59.25 / 59.27 / 59.31, close 54.39 / 54.42 / 54.47.

### 2.9 Registry: every registered variant and its result

`reports/registry/season_guard_20261225.jsonl` (`replay.py registry`). No variant is without a result.

| Variant | Role | Registered (UTC) | Result |
|---|---|---|---|
| `monitor_z-2_N6_FG_seed1` | PRIMARY | 2026-12-25T08:22 | no fire on the candidate, no cost; fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4472 / 4.4476 / 4.4476; pick-right all 59.38 / 59.46 / 59.46, close 54.37 / 54.52 / 54.52; verdict adopt False path None (sound-path reasons: no rows in the subset it targets) |
| `monitor_z-2_N6_AB_seed1` | diagnostic | 2026-12-25T08:22 | fires: 2025 after week 10; guarded v always on +1.2 points (+0.0034% of the error, z +0.97); MAE off / on / guarded 4.4471 / 4.4478 / 4.4476; pick-right all 59.22 / 59.21 / 59.20, close 54.31 / 54.28 / 54.27; 2025: fires after week 10, 8 graded weeks left; the season's loss with the split always on is 3.6 points, guarded 2.4, so +1.2 points (34% of it, +0.019% of the error) is avoided; false fires: none |
| `monitor_z-2_N6_FG_seed2` | diagnostic | 2026-12-25T08:22 | fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4468 / 4.4472 / 4.4472; pick-right all 59.32 / 59.31 / 59.31, close 54.50 / 54.44 / 54.44 |
| `monitor_z-2_N6_FG_seed3` | diagnostic | 2026-12-25T08:22 | fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4470 / 4.4471 / 4.4471; pick-right all 59.25 / 59.27 / 59.27, close 54.39 / 54.42 / 54.42 |
| `monitor_grid_N_Z` | diagnostic | 2026-12-25T08:22 | best cell on net points N 3 Z -2 (+2.4 over four pairs, a grid edge); registered cell N 6 Z -2: A->B 2025 caught after week 10, 0 false of 23, net +1.2; nested walk-forward: A->B seed 1 +1.2 points (z +0.97), 2026 pick N 6 Z -1.5; F->G seed 1 +0.0 points (z +0.00), 2026 pick N 6 Z -2; F->G seed 2 +0.0 points (z +0.00), 2026 pick N 3 Z -2; F->G seed 3 +0.0 points (z +0.00), 2026 pick N 6 Z -1.5 |
| `monitor_targeted_rows` | diagnostic | 2026-12-25T08:22 | A->B seed 1: fires: 2025 after week 13; guarded v always on +0.3 points (+0.0008% of the error, z +0.26); MAE off / on / guarded 4.4471 / 4.4478 / 4.4477; pick-right all 59.22 / 59.21 / 59.20, close 54.31 / 54.28 / 54.26 // F->G seed 1: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4472 / 4.4476 / 4.4476; pick-right all 59.38 / 59.46 / 59.46, close 54.37 / 54.52 / 54.52 // F->G seed 2: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4468 / 4.4472 / 4.4472; pick-right all 59.32 / 59.31 / 59.31, close 54.50 / 54.44 / 54.44 // F->G seed 3: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4470 / 4.4471 / 4.4471; pick-right all 59.25 / 59.27 / 59.27, close 54.39 / 54.42 / 54.42 |
| `monitor_null_false_alarm` | diagnostic | 2026-12-25T08:22 | a level change is switched off in 7.5% of seasons at N 6 / Z -2 (one season-end look 2.3%); power when 2025's A->B weekly effect is the truth: fires in 78% of draws, median after week 9 |
| `monitor_reversible` | diagnostic | 2026-12-25T08:22 | A->B seed 1: fires: 2025 after week 10; guarded v always on +1.2 points (+0.0034% of the error, z +0.97); MAE off / on / guarded 4.4471 / 4.4478 / 4.4476; pick-right all 59.22 / 59.21 / 59.20, close 54.31 / 54.28 / 54.27 // F->G seed 1: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4472 / 4.4476 / 4.4476; pick-right all 59.38 / 59.46 / 59.46, close 54.37 / 54.52 / 54.52 // F->G seed 2: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4468 / 4.4472 / 4.4472; pick-right all 59.32 / 59.31 / 59.31, close 54.50 / 54.44 / 54.44 // F->G seed 3: fires: no fire; guarded v always on +0.0 points (+0.0000% of the error, z +0.00); MAE off / on / guarded 4.4470 / 4.4471 / 4.4471; pick-right all 59.25 / 59.27 / 59.27, close 54.39 / 54.42 / 54.42 |
| `seed_noise_placebo` | diagnostic | 2026-12-25T08:22 | 1 false fire(s) in 6 seasons; fires: 2024 after week 12; guarded v always on +0.4 points (+0.0012% of the error, z +0.51); MAE off / on / guarded 4.4472 / 4.4468 / 4.4468; pick-right all 59.38 / 59.48 / 59.47, close 54.37 / 54.60 / 54.57; season-to-date z from the 6th graded week ranges -2.38 to +2.67 |
| `signal_rookie_share_w6_fixed` | diagnostic | 2026-12-25T08:33 | IN-SAMPLE (found on 2025). A->B seed 1: fires: 2025 after week 6; guarded v always on +3.1 points (+0.0086% of the error, z +2.02); MAE off / on / guarded 4.4471 / 4.4478 / 4.4474; pick-right all 59.22 / 59.21 / 59.23, close 54.31 / 54.28 / 54.29 // F->G seed 1: fires: 2025 after week 6; guarded v always on +0.6 points (+0.0016% of the error, z +0.38); MAE off / on / guarded 4.4472 / 4.4476 / 4.4475; pick-right all 59.38 / 59.46 / 59.47, close 54.37 / 54.52 / 54.52 // F->G seed 2: fires: 2025 after week 6; guarded v always on +1.1 points (+0.0031% of the error, z +0.72); MAE off / on / guarded 4.4468 / 4.4472 / 4.4470; pick-right all 59.32 / 59.31 / 59.33, close 54.50 / 54.44 / 54.48 // F->G seed 3: fires: 2025 after week 6; guarded v always on +2.0 points (+0.0057% of the error, z +1.32); MAE off / on / guarded 4.4470 / 4.4471 / 4.4468; pick-right all 59.25 / 59.27 / 59.29, close 54.39 / 54.42 / 54.43 |
| `signal_rookie_share_w6_walk` | diagnostic | 2026-12-25T08:33 | IN-SAMPLE (found on 2025). A->B seed 1: fires: 2022 after week 6, 2025 after week 6; guarded v always on +4.2 points (+0.0119% of the error, z +2.01); MAE off / on / guarded 4.4471 / 4.4478 / 4.4472; pick-right all 59.22 / 59.21 / 59.26, close 54.31 / 54.28 / 54.35 // F->G seed 1: fires: 2022 after week 6, 2025 after week 6; guarded v always on +3.0 points (+0.0085% of the error, z +1.38); MAE off / on / guarded 4.4472 / 4.4476 / 4.4472; pick-right all 59.38 / 59.46 / 59.49, close 54.37 / 54.52 / 54.55 // F->G seed 2: fires: 2022 after week 6, 2025 after week 6; guarded v always on +3.1 points (+0.0088% of the error, z +1.50); MAE off / on / guarded 4.4468 / 4.4472 / 4.4468; pick-right all 59.32 / 59.31 / 59.35, close 54.50 / 54.44 / 54.52 // F->G seed 3: fires: 2022 after week 6, 2025 after week 6; guarded v always on +4.3 points (+0.0122% of the error, z +1.94); MAE off / on / guarded 4.4470 / 4.4471 / 4.4465; pick-right all 59.25 / 59.27 / 59.31, close 54.39 / 54.42 / 54.47 |
| `monitor_power_curve` | diagnostic | 2026-12-25T08:38 | A->B seed 1: season SE 0.030% of the error; fires 8% (9) at 0%, 24% (10) at 0.025%, 51% (9) at 0.05%, 79% (8) at 0.075%, 94% (7) at 0.1%, 100% (7) at 0.25%, 100% (7) at 0.5%, 100% (7) at 1%, 100% (7) at 2%, 100% (7) at 3% // F->G seed 1: season SE 0.033% of the error; fires 8% (9) at 0%, 22% (9) at 0.025%, 45% (9) at 0.05%, 71% (9) at 0.075%, 88% (7) at 0.1%, 100% (7) at 0.25%, 100% (7) at 0.5%, 100% (7) at 1%, 100% (7) at 2%, 100% (7) at 3% // F->G seed 2: season SE 0.030% of the error; fires 7% (9) at 0%, 24% (9) at 0.025%, 52% (9) at 0.05%, 80% (8) at 0.075%, 94% (7) at 0.1%, 100% (7) at 0.25%, 100% (7) at 0.5%, 100% (7) at 1%, 100% (7) at 2%, 100% (7) at 3% // F->G seed 3: season SE 0.031% of the error; fires 8% (9) at 0%, 23% (10) at 0.025%, 52% (9) at 0.05%, 78% (8) at 0.075%, 94% (7) at 0.1%, 100% (7) at 0.25%, 100% (7) at 0.5%, 100% (7) at 1%, 100% (7) at 2%, 100% (7) at 3% |

## 3. The general mechanism

A design to build from. **Nothing here is built**; everything marked (new) does not exist yet. Sources for the
minutes: `reports/foundation_training_job.md` sections 4 and 5 (step times; about 175 Actions minutes a month cold),
CLAUDE.md "Weekly blend training" (about 1,650 of 2,000 used), and the rebuild's own logs in
`/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/logs/` (`rows_on.log`, `stage1_G.log`, `wf_G_RB_1.log`).

### 3.1 Scope and a guard entry

- **What goes under guard:** an adopted change that has a past season clearly worse (`protocol.season_check`, z
  below `protocol.SEASON_BLOCK_Z`), or any change the owner puts under guard by name. Only changes with their own
  switch can be guarded (the guard needs an off arm).
- **One entry per change** in `data/season_guard.json` (new), under `"changes"`:
  - `id` ("rb_share_split"), `pos` ("RB"), `adopted` (date), `owner` (his words).
  - `switch`: what the guard turns off, as data: `{"kind": "share_split_pos", "remove": ["RB"]}`. The build asks
    `season_guard.is_on(id, season, week)` (new) and `model.season_share_blend` reads the positions through one
    function, `model.share_split_pos()` (new), which is `SHARE_SPLIT_POS` less the positions a fired guard removes.
    No code edit when a guard fires. Each further kind of switch needs its own reader, written when the first
    change of that kind goes under guard.
  - `rule`: `{"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all", "reversible":
    false}` (the registered primary), or `{"kind": "signal", ...}` for a pre-registered signal once one has passed
    its own test (none has: the rookie signal is in-sample).
  - `remembers`: the bad season and where it was measured (`{"season": 2025, "pair": "A->B", "z": -2.10}`).
  - `seasons`: per season `{"state": "on" | "off", "off_after_week": w, "path": [{"week", "rows", "points", "z"}],
    "told": {"page": time, "wrap": week, "scorecard": week}}`. `path` is the weekly season-to-date z, kept whether
    or not it fires.

### 3.2 Where it lives

- **`scripts/season_guard.py` (new), standard library:**
  - `evaluate(pairs, rule) -> state`: `pairs` are graded rows `(week, team-game, off number, on number, actual)`
    for one season. For each week in order it takes `stats.paired_diff` (the existing clustered paired z, the one
    `grade_ledger.blend_vs_own` uses) on rows with week <= w and fires through `protocol.clearly_worse(z)`. No
    second z and no second cut. `GUARD_MIN_WEEKS = 6` is the only new constant.
  - `is_on(change, season, week)`: False for every build week after `off_after_week` of that season; True
    otherwise, a new season included. It answers for the build's week: after a fire the build serves the whole
    off arm (every row, every week), which is what section 2 scored ("guarded = on arm until the fire, off arm
    after").
  - `load(path)`, `page_line(entry)`, `wrap_line(entry)`.
- **`data/season_guard.json` (new):** the entries live on `main` (which changes are guarded is the owner's word, as
  for `data/blend_switch.json`); the per-season state is written by the weekly training job to the `blend-train`
  branch (`guard/season_guard.json`), beside the exports.
- **How the build picks it up:** `board.yml` today runs `git archive FETCH_HEAD models` from `blend-train` and
  `train_weekly.py overlay`. The guard adds `guard` to that archive and an overlay check (same season, a known
  change id, state well-formed). A fire once read is copied to the board's data cache
  (`.cache/season_guard.json`), so an unreadable branch never turns a fired change back on. A missing or broken
  file with no cached fire reads "on" and writes a build-log line.

### 3.3 The hard part: each row's number with and without the change

The monitor needs, for every graded row, the number with the change and the number without, both made only from
data before the game. Three ways:

| | What it is | Cost | Is it the served number? |
|---|---|---|---|
| **A. A second arm in the Tuesday job** | `train_weekly.py` keeps a second RB walk-forward file with the change off (off rows, off store part, off champion numbers, RB matrix, `extend` one week, `current`), then compares the two files' graded rows | About 10 minutes a run, **about 45 a month** in September to December (estimate, below) | The walk-forward number: the export as of week W on week W's rows, value if he plays. `share_split_r4_rebuild.md` uses it as "what a Week 15 build served". It is made on Tuesday, not frozen before kickoff, but from data before the week by construction. Not the same: live statuses and the freshness of RB's weekly rank |
| **B. Both numbers at every build, frozen in the ledger** | The build makes each row twice and the ledger keeps `guard_off_pts` (new) beside `healthy_pts`; `grade_ledger.py` compares them as `blend_vs_own` does | Every full build makes the off rows, their store part and a second score: roughly +20 to 40 s on about 113 build jobs, 40 to 75 minutes a month (not measured), plus a second saved state for fast builds. **And it still needs A's off export every week** | Yes for the on number. The off number is honest only with the off arm's export |
| **C. Base model only** | `own_pts` with and without, same cached fit, no extra median fit | Seconds a build | No. It measures the Base member. The Base walk moved 4.4871 -> 4.4869 with the split; the 2025 loss was in the Blend |

- **Why flipping the input alone is not the off arm.** The Blend's members are fitted on rows that carry the
  change. Feeding the on export rows without it gives a number no arm ever trained. Section 1.3 speaks to it: on
  A -> B in 2025 half of the loss (-1.8 of -3.6 points, z -1.95) sat on rows whose volume number hardly moved,
  i.e. it came through the refit, which an input flip cannot see. Only 3,961 of 7,967 RB rows have a volume
  number that moves at all. So the proxy would have seen about half of the one bad season: not acceptable.
- **B's limits under CLAUDE.md.** Shadow fits are capped at 2 median fits per full build and none on team-news
  builds. B needs no fit at build time only because A supplies the off export; without A it breaks the cap.
- **Recommended: A.** It is the same quantity section 2 back-tested, so the measured false-alarm rate and
  detectable size apply as they stand; it gives the off export the fire needs (3.5); it adds nothing to the 113
  board builds. As a check that the walk-forward number is the page's, the grader adds one line (new,
  `grade_ledger.guard_vs_ledger`): the on arm's number against the ledger's frozen `healthy_pts` on the same rows.
- **Minutes (estimate, not timed on a runner).** From the logs: regenerating rows takes 2 s a week of rows
  (`rows_on.log`); one RB week of `extend` took 47 to 94 s on a shared machine (`wf_G_RB_1.log`); the three
  matrices take 158 to 173 s and RB's is 45% of the bytes; `current` 114 to 265 s for three positions; the
  champion walk under a minute. One RB arm for one week: 5 to 7.5 minutes locally, about 10 on a runner. At 4.3
  runs a month: **about 45 minutes, taking the plan from about 1,650 to about 1,700 of 2,000.** Each further
  guarded change costs the same again.
- **One-off, at switch-on:** the off arm's finished-season rows are the packs before the change. They are saved
  once on `blend-train` as a small delta per season (`guard/<id>/rows_delta_<season>.json.gz`, new; written by a
  generalised `scripts/dev/splitr4/rows.py compose`, which already moves a pack by on minus off), with the off
  arm's store parts and walk-forward file.

### 3.4 The weekly evaluation and the first fire

- **When:** in the Tuesday job (15:17 SAST), after `verify`: new steps `guard_arm` (the off arm, one week) and
  `guard_eval` (`season_guard.evaluate` on the two files' graded rows; writes `guard/season_guard.json` and
  `guard/<id>/pairs_<season>.json.gz`, the paired rows, so CI can re-check the state without numpy). Committed
  with the exports, only after every step passes.
- **On the first fire:**
  1. The state flips in the data file: `"state": "off", "off_after_week": w`. Builds from the next one serve the
     off arm for RB.
  2. A page warning through `inp.warnings` (the pattern of `blend_live.Report.warn`), one sentence, 104
     characters: **"RB numbers use the earlier share rule for the rest of 2027: the new one has missed by more
     since Week 2."** It stays for the rest of the season.
  3. A note to the owner in the wrap's model-check fold (`wrap.py`, beside the scorecard) and in
     `reports/scorecard_2026.md` (`grade_ledger.py`), 133 characters: **"Season guard: RB share rule off after
     Week 10 (z -2.1 over 9 weeks, 0.8 pts more miss). Back in 2028; 1 season in 13 trips by chance."** Before any
     fire the same fold shows one line a week: "Season guard, RB share rule: on; z -0.6 after 9 weeks."
  4. The ledger records which arm served: each RB entry gets `guard_off: ["rb_share_split"]` (new, written in
     `ledger.py` beside `own_model` and `recipe`) and the week's record the guard state, so `grade_ledger.py`
     grades each row against the arm that made it.
- **After the fire** the job keeps extending both arms, so the season's record shows what staying on would have
  done. The state does not come back that season (the reversible form changed nothing in section 2).

### 3.5 The Blend when a guard fires, and the reset

- **Keep a second export; do not fall back to own_model.** The Blend is worth +1.46% at RB; the harm the guard
  protects against is 0.05%. Falling back would cost about thirty times what the guard saves. Accepting the
  mismatch (the on export on off rows) is the unmeasured input flip of 3.3.
- **So option A's `current` step writes the off arm's export every week** to `guard/<id>/models/blend_RB/` on
  `blend-train`. After a fire the build loads it through the usual loader (`blend_live.load_models`), with every
  existing guard (age, `blend_model.MAX_MISSED_FITS`, drift, the output band); any doubt falls back to own_model
  with the usual warning.
- **The wrong arm must be refused.** `blend_model.input_tag` gains `"guard_off": [ids]`, recorded only when
  non-empty (as `rank_extra` and `starter_w` are), and `blend_model.wf_input_problem` refuses a file whose tag
  does not match the build's guard state. The same for the export and for `blend_live.FAST_STATE_VERSION`'s saved
  state (a fast build must not re-score an on state after the fire).
- **Rows.** After a fire the build's rows are the off arm's: this season's week files regenerated with the
  switch read through the guard (2 s a week), finished seasons the packs with the saved delta applied at load.
  The row cache `matrix_rows_<season>_<ww>.json` (`matrix.py`) needs the guard state in its stamp, as
  `own_model.FIELDS_VERSION_ROW` stamps the field version today.
- **Season reset:** `is_on` is True for a season with no state. The first weekly run of a season serves the on
  arm again and starts a new z path; both arms run from Week 2; nothing carries over except `remembers`.

### 3.6 Limits, from section 2

- **Size it can see:** it fires in half of seasons at a true harm of 0.05% of the error (about 3 fantasy points
  over all RBs for a season), 9 in 10 at 0.1%, 23% at 0.025%. The split's pooled effect is about -0.006%.
- **False alarms:** a change that is truly level is switched off in 7.5% of seasons (1 in 13; 38% at least once in
  six seasons), from the weekly looks alone. On top of that, the two arms are separate weekly refits: with nothing
  changed but the tree seed, season-to-date z ran from -2.38 to +2.67 and fired once in six seasons.
- **It is late:** nothing before the 6th graded week, and on the one bad season it fired after week 10 and saved
  1.2 of 3.6 points (34%). The first weeks of any season are unprotected.
- **It reads miss size only.** In 2025 on A -> B the guarded close-pair pick rate was lower (54.48% against
  54.58%).
- **It cannot protect against:** a harm under about 0.05%; a harm that only shows next to another change (the
  2025 reading vanished once R4 was in); a bad first six weeks; a change with no switch; and a wrong off arm (the
  tag check is the defence).
- **The remembered bad season is not on the pair that would be served.** 2025 was A -> B; on F -> G no season is
  below -2.

### 3.7 Tests (offline, numpy hidden)

`tests/test_season_guard.py` (new), on synthetic rows; each rule broken on purpose must fail one:

- fires at the first week with z below the cut and at least 6 graded weeks; z exactly -2.0 does not fire; 5 weeks
  do not fire; the cut is `protocol.SEASON_BLOCK_Z` (patching it moves the fire);
- once off, off for every later week of that season whatever the z does; on again next season;
- the control (off equals on) never fires and scores exactly 0;
- `model.season_share_blend("RB", 9)` is the window alone under a fired guard and the derived weight otherwise;
  WR and TE never move with RB's guard;
- a walk-forward file, export or fast state from the other arm is refused, and the refusal falls back to
  own_model with a page warning;
- an unreadable state file keeps a cached fire; with no cached fire it reads "on";
- both sentences fit `model.SAY_MAX` (2 sentences, 140 characters) and say no jargon;
- the ledger entry carries `guard_off` and the grader splits on it;
- workflow agreement (the numpy job's PyYAML test): `board.yml` archives `guard`, the training job commits it
  only from `main` to `blend-train`.
- Plus a replay: `build_board.py --replay` of one past week with a forced fire, boards before and after
  (`scripts/dev/boards.py`), and a mutation run (`scripts/dev/mutate.py`) on `season_guard.py`.

### 3.8 How it fits `protocol.verdict`: a proposal only

Nothing is edited. Today (owner, 24 Dec): any single season, 2026 included, blocks below z -2 on every path.
Proposed wording for the owner to approve or not:

> **A season clearly worse blocks unless the change is under a season guard.** A change that passes its path
> apart from one season below z -2 may be adopted on the owner's word with a guard entry: it is switched off for
> the rest of any season in which its season-to-date z falls below -2 after 6 graded weeks, and on again the next
> season. Two or more seasons clearly worse still block. The guard is insurance, not evidence: the verdict
> reports the season and "guarded", never a gain from the guard.

In code that would be one argument, `protocol.verdict(..., guarded=False)` (new): with True and exactly one
blocked season the verdict returns the path it would otherwise have, with `guarded: [season]`; the default is
today's rule. **RB's split does not need this change** (section 4: it is not blocked).

### 3.9 Build estimate: L, in five small jobs

| Job | Size | Files | Don't touch |
|---|---|---|---|
| 1. `season_guard.py`, the state file's shape, its tests | S | `scripts/season_guard.py`, `tests/test_season_guard.py`, `data/season_guard.json` (all new) | `model.py`, `blend_*.py`, workflows |
| 2. The second arm in the weekly job | M | `scripts/dev/train_weekly.py` (`guard_arm`, `guard_eval`, `save-store` patterns), a rows-delta tool from `scripts/dev/splitr4/rows.py`, `tests/test_train_workflow.py` | `model.py`, `build_board.py`, `board.yml` |
| 3. The build reads the guard (rows, tag, second export, fast state, warning) | M to L, the risky one; independent reviewer | `scripts/model.py`, `scripts/matrix.py`, `scripts/blend_model.py`, `scripts/blend_live.py`, `.github/workflows/board.yml`, `tests/test_share_split.py` | `train_weekly.py`, `grade_ledger.py`, `index.html` |
| 4. Ledger, grader, wrap line, scorecard | S | `scripts/ledger.py`, `scripts/grade_ledger.py`, `scripts/wrap.py` | everything in job 3 |
| 5. `protocol.verdict(guarded=)` and the rule text, only if the owner approves 3.8 | S | `scripts/protocol.py`, `tests/test_protocol.py`, CLAUDE.md, `reports/rules_detail.md` | all of the above |

Jobs 1 and 4 can run side by side; 2 then 3 alone; a full check (rows rebuilt, a replayed fire) at the end.

**A smaller form (M: jobs 1, 2 and 4 only): watch and tell.** The weekly job keeps the second arm and the z path,
the wrap and scorecard show it, and a fire raises the page warning "RB share rule has missed by more since Week 2:
check the wrap." The owner then says the word and the switch changes at the next weekly fit, with the off export
already there. It leaves out job 3, the only part that changes what a build serves by itself. Against stakes of 1
to 3 fantasy points a season, this is the proportionate build; the automatic form is what the owner's words ask for.

## 4. What switching RB on needs

Nothing below is done. The switch changes only on the owner's word.

### 4.1 The honest read

- **By today's rules RB's split is not blocked.** On the pair that would be switched on (F -> G), on three tree
  seeds: miss size 4.4472 -> 4.4476, 4.4468 -> 4.4472, 4.4470 -> 4.4471 (-0.009%, -0.008%, -0.002% of the error;
  mean -0.006%, about 0.0003 points a row). The same arm on another seed moves by +0.009%, so this is inside a
  seed's noise.
- **Pick-right:** all pairs +0.08, -0.01, +0.02 points of a per cent; close pairs 54.37 -> 54.52%, 54.50 ->
  54.44%, 54.39 -> 54.42%.
- **Seasons:** none clearly worse on any seed. 2025 reads z -0.14, -0.63, -1.15; the weakest season is 2022
  (-1.16, -1.72, -1.04); 2026 is up on every seed (z +0.7 to +2.2). `protocol.verdict` with
  `protocol.season_check` returns the sound path on all three seeds (pooled, 2026 and targeted-rows z all at or
  above -1).
- **What it buys:** the share itself is better (RB target share +2.79% of the share error, z 6.4; carries
  +0.80%, z 3.4). Served points: nothing gained, nothing clearly lost.
- **Does section 2 change that? No.** The monitor never fires on F -> G on any seed (lowest season-to-date z
  -1.75, -1.78, -1.67), so with or without the guard the served numbers of 2021-26 are the same. The guard is
  insurance against a season that has not happened on this build.
- **One caution.** The evidence is on arm G, which sits on the seven-value build F. The live build is H (TE's two
  R4 values dropped). RB on H differs from RB on F by 0.0005 points on average (largest 0.03), so the reading
  should carry, but "H + RB" itself has not been scored. The rebuild below scores it before anything is pushed.

### 4.2 The code change

- **One tuple:** `scripts/model.py`, `SHARE_SPLIT_POS = ("WR", "TE", "RB")`. RB's values are already in place
  (`SEASON_SHARE_BY_GAMES["RB"] = (0.75, 4)`, `SEASON_CARRY_BY_GAMES["RB"] = (0.35, 6)`).
- **`own_model.FIELDS_VERSION` 19 -> 20. Yes, a bump is needed.** The code's own rule: "bump when a field's
  definition changes", and `model.py` says the split "changes `vol`, `share`, `carry_share` and `exp_targets` on
  RB, WR and TE rows: a FIELDS_VERSION bump and the Blend's stores rebuilt first". WR and TE went on at 19 the
  same way. Without a bump, a version-19 RB walk-forward file made with the split off carries the same tag as
  one made with it on, and `blend_model.wf_input_problem` (which reads the tag's `fields`),
  `train_weekly.check_champ_fields` and the row stamp `own_model.FIELDS_VERSION_ROW` (which refills a cached
  week's rows) could not tell them apart.
- **Tests that cover it:** `tests/test_share_split.py` (5 tests, passing untouched today). Two of them pin the
  shipped state and must change with the switch: `test_shipped_on_at_wr_and_te_only` (`LIVE == (True, ("WR",
  "TE"))`, and "a back, four games: the window alone") becomes all three positions at version 20 or later;
  `test_on_covers_only_the_named_positions` and the off/on arithmetic already exercise RB by patching. The
  version pins move 19 -> 20: `tests/test_fs_champ.py`, `tests/test_own_model.py`, `tests/test_rain_switch.py`,
  `tests/test_derived_r4.py`. `tests/test_offline.py` rule 1 covers the split by games.

### 4.3 The training-data rebuild

- **Arm G cannot be reused as it is.** Three reasons: it sits on F, not H (its pooled member H5 was fitted on TE
  rows with TE's two dropped values); its files are tagged version 19, which the version-20 loader refuses; and
  its packs and champion numbers come from the seven-value code. A and B on seeds 2 and 3 were never made, so
  nothing there helps either. G stays the check: the new RB file should match it to about 0.0005 points.
- **A fresh arm "H + RB" at version 20**, with the tools of `scripts/dev/splitr4/`:
  1. `arm.sh make <name> WR,TE,RB 1` (a code copy with the tuple set, and `rows.py compose`: this season's RB
     rows from the on regeneration; the committed packs' RB rows moved by on minus off). `rows.py` refuses the
     tree's own packs, so `PACKS` must be a copy in which RB has not yet been moved: today's
     `data/training/rows_2020..2025.json.gz` qualify for RB (they carry WR/TE's move only), composed for RB alone.
     This is the mistake the last round caught (a second move); the tool needs a small change to take "positions
     still to move".
  2. `arm.sh store <name>` (store, labels, the champion walk `setup_champ.py`, the three matrices).
  3. `arm.sh wf <name> RB|WR|TE` (`rebuild.py`: RB by `blendrb/rebuild_rb.py`, WR and TE by `train_blend.extend`).
     All three, because every file's tag must read 20. WR and TE should come out equal to H's row for row, as WR
     did between F and H (largest difference 0.00); that equality is the check that RB's switch touches no WR or
     TE row. In the saved regenerations QB, K and DEF rows are identical off and on, and a row's fields read his
     own shares only, so no WR/TE move is expected.
  4. `score.py pair` for RB (H -> H + RB) through `protocol.verdict`, and `replay.py` for the latest week.
  5. Exports with `train_blend current`, accepted by the live loader (`train_weekly.py _step verify`).
- **How long last time** (the scratch logs, 4 shared cores): regenerating every season's rows 3 minutes 14
  seconds; one arm's `make` + `store` 15 minutes 40 seconds; RB's walk-forward file 33 minutes 45 seconds; arm H
  end to end (three positions in parallel) about 50 minutes. A cold feature store first costs 16 minutes more
  (the report: the machine's cache was lost once). **About an hour of machine time for one seed**; the three-seed
  check on H + RB adds two RB tree refits per arm (as `arm.sh wf ... 2` and `3`).
- **Graded weeks.** The arms end at 2026 Week 15. A rebuild now runs through the latest graded week.

### 4.4 The blend-train push (the owner's OK, each time; never done by an agent)

Merge first (main's code must read version 20 before the stores arrive). Then
`python3 scripts/dev/train_weekly.py save-store <a checkout of origin/blend-train>`, commit, push: the same 30
files as on 23 Dec (`reports/share_split_r4_rebuild.md`, "After the merge"): the three walk-forward files
(`wf/RB|WR|TE.json.gz`), the exports (`models/blend_RB|WR|TE/`), the champion's numbers
(`bakeoff/champ.json.gz`) and the store parts (`fstore/bm_2020..2026`, `fstore/lb_2026`). Then one dispatch of
`train_blend.yml` with `force: true` before Tuesday's run. Until the push the board serves main's `data/models`.
From January the training job has no cron, so the push can wait for the off-season rebuild if the owner prefers.

### 4.5 The board change this week

- **No board build was run.** RB's number on the page is the Blend's, so an honest before and after needs RB's
  rebuilt export; patching the tuple in a saved build would be the input flip of 3.3 (the on rows through an
  export fitted without them). The saved boards in `/tmp/claude-0/s/411218860976/scratchpad/rangek/` were not
  used.
- **The size, from the two walk-forward files' own Week 15** (the export as of Week 15 on that week's rows, F
  against G; `python3 scripts/dev/seasonguard/size.py`):

| | Rows | Mean move, points | 90th percentile | Largest | Moved 0.3+ | MAE |
|---|---|---|---|---|---|---|
| RB, 2026 Week 15 | 91 | 0.035 | 0.074 | 0.13 | 0 | 3.749 -> 3.738 |
| the week's top 24 | 24 | 0.030 | 0.057 | 0.10 | 0 | 5.705 -> 5.698 |
| RB, all of 2026 | 1,069 | 0.032 | 0.069 | 0.45 | 1 | 4.482 -> 4.480 |
| RB, 2021-26 | 7,967 | 0.038 | 0.085 | 0.49 | 14 (none 0.5+) | 4.447 -> 4.448 |
| a reseed alone, Week 15 | 91 | 0.037 | 0.083 | 0.14 | 0 | 3.749 -> 3.739 |

- **Expected on the page: nothing a manager would see.** A typical RB moves 0.03 to 0.04 points, the largest in
  Week 15 0.13, no start/sit order among the top 24 is likely to change, and a reseed moves the same rows as far.
  (The 0.046 quoted in `share_split_r4_rebuild.md` for RB Week 15 is the build against both switches off, i.e.
  R4, not RB's split.) WR, TE, QB, K and DEF numbers do not move.

## Rest-of-season totals (29 Dec 2026)

**Owner, 29 Dec 2026 (option card): "Rest-of-season totals (Recommended)"**: the season guard for the delivery
switch-on (`later_delivery`; "Switch on anyway", same day) watches rest-of-season totals, not weekly rows. (This answer
was given by the round brief; it is not yet a line in `reports/owner_decisions.jsonl`.) Owner 25 Dec 2026, "Watch and
tell (Recommended)", still holds: a fire tells, the owner's word switches off.

**Why.** On the arm the board serves (`reports/delivery_on.json`, `reports/derived_later.md` "What the served switch
scores") the weekly measure is better in all six seasons, so a weekly guard could never fire; the rest-of-season sums
are clearly worse in 2023 (z −3.35) and 2024 (z −2.31). The 2022 z −2.24 the entry remembered was job 7's cell-table
arm, which the board does not serve.

**The measure** (`season_guard.py`, rule key `measure`: `"weekly"`, the default and every other entry, byte-identical;
`"ros_sum"`, kind `monitor` only, anything else makes the entry "not evaluated"). Rows are
`{week: target week, origin: week published, key: player, cluster: team_season(season, team), off, on, actual}`. At
each graded week W (graded weeks counted, not week numbers) the rows with week ≤ W are summed per (key, origin); d =
|off_sum − actual_sum| − |on_sum − actual_sum| through `stats.paired_diff`, clustered by team-season; a path row's
`rows` is the number of groups. Fire = the first W at least the 6th graded week with `protocol.clearly_worse(z)`. One
walk (`walk(..., measure=)`, a grouping step `_totals` before the same `paired_diff` call). The lines name it:
"Later-week delivery settings, rest-of-season totals: season so far z −1.2 after Week 12; watching." and on the page
"Later-week delivery settings: rest-of-season totals have missed by more this season (z −2.4 after Week 9): see the
Wrap." (≤ 140 characters, two sentences; `tests/test_season_guard_ros.py`).

**`data/season_guard.json` `later_delivery`:** `"remembers": {"measure": "ros_sum", "seasons": [{"season": 2023, "z":
-3.35}, {"season": 2024, "z": -2.31}]}`, `"rule": {"kind": "monitor", "measure": "ros_sum", "min_weeks": 6, "z":
"protocol.SEASON_BLOCK_Z", "rows": "all"}`, owner words appended "Rest-of-season totals (Recommended) (option chosen,
29 Dec 2026)". id, switch and label unchanged.

### Back-test (registered before any score)

`scripts/dev/deliveryguard/backtest.py` (results `reports/delivery_guard_ros.json`; registry
`reports/registry/delivery_guard_ros_20261229.jsonl`, committed 8fb603a3 before any score, one result line per
variant). The live `season_guard.evaluate` with the entry's rule, season by season, on `scripts/research_delivery_on.py`'s
frame (imported, not edited): off = today's served pooled factor, on = the served factor with the six derived values,
both fitted point-in-time on the seasons before; TODAY's population, target weeks w0+1 .. 17, zeros included; 2021-26
scored, 2020 trains only. 0 seeds (no arm refits trees or boosted models); no tuning (min_weeks 6 and the cut are
fixed by protocol), so no nested step.

**Verdict.** `protocol.verdict` does not apply to the primary: it is a guard measure that changes no projection, and
its registered expectation was not a gate. The switch it guards was put on by the owner's word ("Switch on anyway",
29 Dec 2026); that switch's own `protocol.verdict` on the served arm is in `reports/derived_later.md` "What the served
switch scores". The primary met its registered expectation (fires 2023 and 2024 only); the team-game diagnostic did not
(see below). PM check, 29 Dec 2026 (ran on Opus, the Fable call failed; owner 26 Dec: "Carry on on Opus (Recommended)").

**Miss size first.** Seasons equal: rest-of-season sum MAE 24.584 → 24.950 (−1.49%), weekly MAE 6.0644 → 6.0002
(+1.06%). **Pick-right: 0 by construction** (one pooled factor per position, origin and horizon rescales both players
of a pair; `delivery_on.json`: 0.000 points pooled and in every season).

| Season | Fires (primary) | Lowest z from the 6th graded week | Week-17 z | delivery_on ros_sum z | Origin rows | Sum MAE off → on | Weekly MAE off → on | Weekly guard (diag.) fires (final z) | Team-game clusters (diag.) fires (final z) |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | none | −0.90 | +2.61 | +2.61 | 4,237 | 26.768 → 25.955 (+3.04%) | 6.240 → 6.114 (+2.01%) | none (+8.23) | none (+6.25) |
| 2022 | none | −1.92 | −1.53 | −1.53 | 4,051 | 25.576 → 26.257 (−2.66%) | 5.982 → 5.933 (+0.82%) | none (+2.71) | Week 8 (−4.00) |
| 2023 | **Week 8** (z −2.76) | −3.67 | −3.35 | −3.35 | 4,037 | 23.909 → 25.038 (−4.72%) | 5.931 → 5.886 (+0.77%) | none (+2.54) | Week 8 (−7.57) |
| 2024 | **Week 15** (z −2.04) | −2.34 | −2.31 | −2.31 | 4,049 | 27.256 → 28.128 (−3.20%) | 6.162 → 6.139 (+0.38%) | none (+1.38) | Week 8 (−5.60) |
| 2025 | none | −1.55 | −0.79 | −0.79 | 4,178 | 25.793 → 26.055 (−1.01%) | 6.092 → 6.002 (+1.48%) | none (+5.41) | Week 8 (−1.93) |
| 2026 | none | −0.96 | −0.30 | −0.30 | 2,795 | 18.202 → 18.267 (−0.36%) | 5.979 → 5.928 (+0.85%) | none (+2.96) | none (−0.63) |

- **As expected:** fires in 2023 (Week 8, the first week allowed: the 6th graded week; Week 7 was already z −2.23)
  and 2024 (Week 15); 2021, 2025 and 2026 do not fire; 2022 does not (lowest −1.92 at Week 8). The last graded week's
  z ties `delivery_on.json`'s ros_sum season z to 4 decimals in every season, with the same origin rows. 2026's frame
  ends at its latest graded week (Week 12 here), so its "Week-17 z" is the z there.
- **Weekly guard on the served arm (diagnostic):** never fires (final z +1.38 to +8.23): why `later_delivery` moved
  off weekly rows.
- **Clusters matter (diagnostic):** with the origin team-game as the cluster the z is about 2.3 times larger and 2022
  and 2025 fire too (both Week 8). A player's rest-of-season totals from neighbouring origin weeks share most of their
  target weeks, so team-game clusters understate the SE. The registration expected the cluster choice not to change
  which seasons fire; it does. **The live rows must carry team-season clusters** (`season_guard.team_season`); the
  ledger rows the weekly job feeds the guard (task r2-t2) should be keyed that way.

### Live path (29 Dec 2026, task r2-t2)

**What the ledger logs** (`ledger.ros_fields`, private ledger only; the full board's `ros` is already public, so
`display.public_board` gains nothing): each owner-board entry whose card carries `ros.delivery` keeps
`ros_weekly` (ros.weekly, the delivered values), `ros_if_plays` (ros.weekly_if_plays) and `ros_delivery` (the
factors), each `{week: value}` over the delivered later weeks only, overwritten by each pre-kickoff build and frozen at
his kickoff like the rest of the entry. Not in `FIRST_KEYS`. Absence-priced cards and DEFs have no `ros.delivery`, so
nothing is logged (off = on there). Wide rows ("league") do not carry a skill player's `ros` and `ledger_wide.py` was
not widened, so the live guard reads the owner's board only: about 16 players × 16 origin weeks ≈ 250 (player,
origin) groups and ≈ 2,200 (player, origin, target week) rows a season, about 90 KB of ledger JSON, across about 13-16
team-season clusters (far fewer than the back-test's ~4,000 origin rows over 32 teams, so the live z is noisier).

**How the rows are formed** (`season_guard.ledger_ros_pairs`, kind `derived_later_value` in `ROS_LEDGER_KINDS`, only
when the entry's `rule.measure` is `"ros_sum"`): the origin is a player's week-w0 graded ledger row
(`grade_ledger.entry_row`, published before his week-w0 kickoff). For each delivered week t > w0 that is graded: **on**
= `ros_weekly[t]`; **off** = `ros_if_plays[t]` × `delivery.TABLE_TODAY["pooled"][min(t − w0, 5)]`, rounded to 2 dp as
`delivery.deliver` rounds (what main served before the switch); **actual** = Sleeper's scored points for week t under
league scoring from the stat lines grade_ledger already loads (`grade_ledger.actual_lookup`; 0 when he did not play;
an unread week is counted in `missing_actual` by week and left out, never filled in); **cluster** =
`team_season(season, team)` of the origin row; key = player id, origin = w0. A week counts as graded once it has a
graded row and no row waiting for its game (`grade_ledger.graded_weeks`). `write_ledger_state` evaluates the entry
through `season_guard.evaluate` (the one evaluator) into `.cache/season_guard_ledger.json`, and `_merge_ledger` merges
it like the other ledger kinds; a soft failure is a note, never a failed grade.

**First live season: 2027.** 2026's ledger has no logged rest-of-season weeks, so its `later_delivery` season reads
"no graded week of 2026 yet" (dry run of `grade_ledger.py` on the ledger as of 29 Dec 2026: `later_delivery 2026:
watch, 0 weeks`, no warnings). The first rows are logged from Week 1 of 2027; its first possible fire is the 6th graded
target week.

Tests: `tests/test_season_guard_ros_ledger.py` (deploy gate): logging only with `ros.delivery` and never in "first";
hand-checked off/on (TABLE_TODAY) with undelivered weeks skipped, unread actuals counted, team-season clusters and
ungraded weeks ignored; a synthetic season like 2023 (actuals follow today's table) flags after the 6th graded week,
one like 2026 (actuals between the two tables) does not. Switching off to `delivery.TABLE` fails three tests, the
2023-like one included.

### Wording replaced (archived verbatim)

| Date | Where | Old text | New text |
|---|---|---|---|
| 29 Dec 2026 | `CLAUDE.md`, "Season guard: watch and tell" | "then a normal switch PR). First entry: the RB share split." | "then a normal switch PR). A guard watches weekly rows or rest-of-season totals (rule.measure `ros_sum`; `later_delivery`, owner 29 Dec 2026: "Rest-of-season totals (Recommended)"). First entry: the RB share split." |
| 29 Dec 2026 | `.claude/rules/injuries.md`, "Later weeks are counted at what players deliver" | "2022 season guard (`later_delivery`)" | "a season guard on rest-of-season totals (2023 z −3.35, 2024 z −2.31; `later_delivery`)" |
| 29 Dec 2026 | `data/season_guard.json` `later_delivery` | `"remembers": {"season": 2022, "z": -2.24}`; `"rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"}`; owner `["Switch on anyway (option chosen, 29 Dec 2026)"]` | as above (measure ros_sum, 2023 and 2024 remembered, the second owner line appended) |
| 29 Dec 2026 | `tests/test_season_guard.py` `LaterDeliveryGuard` | "It remembers 2022, z -2.24 (joint_nested_delivered's one season clearly worse, reports/derived_later.md)." and its `remembers`/`rule` assertions | "Since 29 Dec 2026 ("Rest-of-season totals (Recommended)") it watches rest-of-season totals and remembers 2023 (z -3.35) and 2024 (z -2.31) ..." with the new values |

Still saying "2022" and left alone (outside this task's files): the docstrings of `scripts/derived_later.py` (lines 7
and 26) and `scripts/delivery.py` (line 31).

The whole `CLAUDE.md` bullet before (29 Dec 2026), verbatim:

- **Season guard: watch and tell** (owner, 25 Dec 2026; `data/season_guard.json`, `scripts/season_guard.py`, `reports/season_guard_integrate.md`): a guarded change whose season so far is below z −2 after 6 graded weeks is flagged on the owner's board, the Wrap and the scorecard; nothing switches off by itself, his word does (`python scripts/season_guard.py answer <id> <season> off|keep`, then a normal switch PR). First entry: the RB share split.

The whole `.claude/rules/injuries.md` bullet before (29 Dec 2026), verbatim:

  - **Later weeks are counted at what players deliver** (`scripts/delivery.py`, `waivers.delivered` after `absence_ros`): 0.940, 0.910, 0.883, 0.856, 0.848 one to five weeks out, falling to 0.715 fifteen weeks out and beyond (QB/RB/WR/TE/K; DEF full; this week never). **Derived settings on** (owner, 29 Dec 2026: "Switch on anyway"; `derived_later.ON`, `reports/derived_later.md`): the table is fitted on level 12+, any chance of playing, 15 horizons; what the board serves scores weekly miss size +1.06% (z 9.2) but rest-of-season sums 1.49% worse (z −2.6), pick-right unchanged (0 by construction: one factor per horizon), `reports/delivery_on.json`; job 7's cell-table arm read +0.63% and 2.69% worse; 2022 season guard (`later_delivery`); switched off, main's 5-horizon table returns (`delivery.TABLE_TODAY`). Never on an absence-priced card, never under `p_back`. Delivered: `ros.weekly`, `value`, `playoff_avg`; beside them `ros.weekly_if_plays`, `ros.delivery`, `value_if_plays`, `playoff_avg_if_plays`. Importance sims draw misses from the same table (`bid_value._hazard`, `waivers.sim_weeks`). The page shows if-plays per week: every shown rest-of-season week reads `players[].ros.value_if_plays` (`rosWk`: lineup row, Waivers K/DEF "Yours", drop lines; a spare K/DEF shows "spare"); gains, costs and bids stay delivered (audit row 7). (d: Model › Later weeks are counted at what players deliver)
