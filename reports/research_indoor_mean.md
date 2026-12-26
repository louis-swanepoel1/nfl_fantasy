# Indoor mean lift: task T1, the served mean by roof and role, and the gate

Research only; nothing live changed. Script `scripts/research_indoor_mean.py measure` (`--ledger --record`), gate file `reports/runs/indoor-mean/t1-gate.json`, registry `reports/registry/indoor_mean.jsonl` (`mean_gate`). Pre-registration: commit ed0c51e9, before any measurement on the served mean.

## Result

**The gate is open: two role cells pass, with opposite signs. Not stopped at the gate.**

- **Lead backs indoors score more than their mean says:** +0.93 points given the mean (z +2.57, 871 indoor rows, 5 of 6 seasons positive). Raw: indoor lead backs score 5.1% over the sum of their means (leftover +0.75, z +2.4); outdoors 0.8% under (−0.11).
- **Other backs indoors score less than their mean says:** −0.31 points given the mean (z −2.03, 1,587 indoor rows, 5 of 6 seasons negative). Raw: indoors 3.7% under their means (−0.20, z −1.6); outdoors 2.0% over (+0.11, z +1.2). This cell clears the bar by 0.03 of a z.
- **WR, TE, all RB and all three together are closed** (|z| 0.7 to 1.0).
- **Target set T = lead backs and other backs** (the registered rule: the union of the open role cells), which is every RB.

**What the next task must know.** The registered primary applies **one** multiplier to all of T. On all RBs the indoor gap is small (+0.11 points, z +0.72; ratio indoors 1.016 against 1.004 outdoors, about +1.3%), because the two open cells pull in opposite directions (lead about +6%, other backs about −6% in ratio terms). So the primary as registered is expected to move the mean by about 1% for every indoor RB, which helps lead backs a little and hurts the others a little. The role-specific form is the registered diagnostic `per_role`, which can never adopt; making it adoptable would be a new idea with a new name and its own registration. T1 changes neither: the rule and the primary stand as registered.

**How much to trust it.** Six cells were tested; about 0.3 are expected past |z| 2 by chance, two were. The lead cell is the one the lead-backs report already pointed at (that was on the median number: +0.82, z +2.3; on the real mean it is +0.93, z +2.57), so it is a confirmation on the right number, not a new search. The other-RB cell was not predicted, sits at the bar, and about a third of its raw gap is the outdoor side running over. Clustering by game instead of team-game gives the same reading (lead z +2.67, other RB z −2.06). The median is level in both cells (lead: 51.7% of indoor rows finish above the median number against 50.7% outdoors), so this is a gap in the mean only; the ranking number does not move.

### Miss size of the mean, by gate cell (points; all seasons 2021-26)

| Cell | Roof | Rows | MAE of mean | RMSE of mean | Mean leftover (z) | Points / mean | Above the median number |
|---|---|---|---|---|---|---|---|
| RB+WR+TE | indoor | 9095 | 4.36 | 6.25 | +0.04 (+0.6) | 1.005 | 47.7% |
| RB+WR+TE | outdoor | 20435 | 4.18 | 5.90 | -0.02 (-0.5) | 0.997 | 47.0% |
| Lead RB (om_lead >= 0.5) | indoor | 871 | 6.93 | 9.24 | +0.75 (+2.4) | 1.051 | 51.7% |
| Lead RB (om_lead >= 0.5) | outdoor | 1938 | 6.35 | 8.15 | -0.11 (-0.6) | 0.992 | 50.7% |
| Other RB | indoor | 1587 | 3.53 | 4.99 | -0.20 (-1.6) | 0.963 | 46.0% |
| Other RB | outdoor | 3571 | 3.78 | 5.28 | +0.11 (+1.2) | 1.020 | 47.4% |
| All RB | indoor | 2458 | 4.73 | 6.80 | +0.14 (+1.0) | 1.016 | 48.0% |
| All RB | outdoor | 5509 | 4.68 | 6.44 | +0.03 (+0.3) | 1.004 | 48.6% |
| TE | indoor | 2513 | 3.21 | 4.77 | -0.02 (-0.2) | 0.997 | 43.3% |
| TE | outdoor | 5571 | 3.04 | 4.51 | +0.09 (+1.4) | 1.020 | 44.4% |
| WR | indoor | 4124 | 4.84 | 6.68 | +0.01 (+0.1) | 1.002 | 50.2% |
| WR | outdoor | 9355 | 4.56 | 6.28 | -0.11 (-1.7) | 0.986 | 47.6% |

Pick-right on close pairs is untouched by anything here: it reads the median number, which this project never moves.

### The registered gate

d = the indoor coefficient in points on [1, served mean, indoor flag] (role intercepts in the group cells), SEs clustered by team-game (season-week-team). Open = pooled |z| >= 2, 300+ indoor rows, and 4 of 6 seasons with the pooled sign.

| Cell | Indoor rows | Outdoor rows | d | SE | z | z (game clusters) | Seasons with the sign | Verdict |
|---|---|---|---|---|---|---|---|---|
| RB+WR+TE | 9095 | 20435 | +0.066 | 0.073 | +0.89 | +0.81 | 4/6 | closed |
| Lead RB (om_lead >= 0.5) | 871 | 1938 | +0.926 | 0.361 | +2.57 | +2.67 | 5/6 | **OPEN** |
| Other RB | 1587 | 3571 | -0.311 | 0.153 | -2.03 | -2.06 | 5/6 | **OPEN** |
| All RB | 2458 | 5509 | +0.114 | 0.159 | +0.72 | +0.75 | 3/6 | closed |
| TE | 2513 | 5571 | -0.097 | 0.113 | -0.86 | -0.86 | 2/6 | closed |
| WR | 4124 | 9355 | +0.128 | 0.122 | +1.04 | +0.97 | 5/6 | closed |

Target set: **lead, other_rb** (the union of the open role cells). Cells expected past |z| 2 by chance: about 0.27 of 6.

### The gate by season (d, z in brackets, indoor rows in square brackets; 2026 is one season, through Week 15)

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| RB+WR+TE | +0.17 (+0.9) [1440] | -0.01 (-0.1) [1500] | +0.03 (+0.2) [1527] | -0.02 (-0.1) [1731] | +0.18 (+1.0) [1710] | +0.01 (+0.1) [1187] |
| Lead RB (om_lead >= 0.5) | +0.19 (+0.2) [136] | +1.58 (+1.8) [148] | -0.42 (-0.6) [146] | +2.10 (+2.6) [170] | +0.87 (+0.9) [158] | +1.15 (+1.1) [113] |
| Other RB | -0.21 (-0.5) [244] | -0.17 (-0.5) [293] | -0.49 (-1.6) [267] | -0.24 (-0.7) [294] | -0.68 (-1.9) [295] | +0.06 (+0.1) [194] |
| All RB | -0.07 (-0.2) [380] | +0.39 (+1.1) [441] | -0.48 (-1.5) [413] | +0.62 (+1.7) [464] | -0.15 (-0.4) [453] | +0.44 (+1.0) [307] |
| TE | +0.22 (+0.8) [388] | +0.02 (+0.1) [416] | +0.25 (+0.9) [403] | -0.75 (-2.9) [485] | +0.09 (+0.3) [476] | -0.43 (-1.4) [345] |
| WR | +0.28 (+0.9) [672] | -0.31 (-1.1) [643] | +0.18 (+0.6) [711] | +0.06 (+0.2) [782] | +0.44 (+1.6) [781] | +0.04 (+0.1) [535] |

A single season of indoor lead backs is 113 to 170 rows, so every season cell there is thin (under 300); only the pooled cell is not. Lead backs: five seasons positive, 2023 negative (−0.42, z −0.6). Other backs: five negative, 2026 level (+0.06). TE 2024 is −0.75 (z −2.9) on its own, but TE pooled is level and only 2 of 6 seasons share its sign.

## Beside the gate (never a gate)

### Fixed dome against closed retractable roof; open roof against outdoors

Same regression with dome and closed as separate flags (reference: outdoors and open together); the open flag is fitted inside the outdoor rows.

| Cell | Dome d (z) [rows] | Closed d (z) [rows] | Dome − closed (z) | Open vs outdoors d (z) [rows] |
|---|---|---|---|---|
| RB+WR+TE | +0.05 (+0.6) [5337] | +0.08 (+0.8) [3758] | -0.03 (-0.3) | +0.36 (+1.8) [819] |
| Lead RB (om_lead >= 0.5) | +0.82 (+1.9) [522] | +1.09 (+2.0) [349] | -0.28 (-0.4) | +1.22 (+1.4) [80] thin |
| Other RB | -0.35 (-1.9) [907] | -0.26 (-1.2) [680] | -0.09 (-0.3) | +0.52 (+0.9) [136] thin |
| All RB | +0.06 (+0.3) [1429] | +0.18 (+0.8) [1029] | -0.12 (-0.4) | +0.79 (+1.7) [216] thin |
| TE | -0.01 (-0.0) [1467] | -0.22 (-1.6) [1046] | +0.22 (+1.2) | +0.36 (+1.1) [240] thin |
| WR | +0.07 (+0.5) [2441] | +0.21 (+1.2) [1683] | -0.13 (-0.6) | +0.12 (+0.4) [363] |

Dome and closed agree in every cell (largest difference z 1.2, at TE). For lead backs both are positive (dome +0.82, closed +1.09). Open retractable roofs lean positive in every cell (RB+WR+TE +0.36, z +1.8), but the role cells there are thin (80 to 363 rows); they stay on the outdoor side, as registered.

### Raw numbers by roof class and role

| Cell | Roof | Rows | Mean leftover (z) | Points / mean | Squared error of mean | RMSE | MAE of mean | Above the median number |
|---|---|---|---|---|---|---|---|---|
| RB+WR+TE | closed | 3758 | +0.06 (+0.6) | 1.008 | 38.2 | 6.18 | 4.22 | 48.0% |
| RB+WR+TE | dome | 5337 | +0.02 (+0.3) | 1.003 | 39.6 | 6.29 | 4.46 | 47.5% |
| RB+WR+TE | open | 819 | +0.33 (+1.7) | 1.047 | 35.6 | 5.97 | 4.30 | 50.3% |
| RB+WR+TE | outdoors | 19616 | -0.03 (-0.8) | 0.995 | 34.8 | 5.90 | 4.18 | 46.9% |
| Lead RB (om_lead >= 0.5) | closed | 349 | +0.89 (+1.7) | 1.060 | 93.6 | 9.68 | 7.02 | 52.7% |
| Lead RB (om_lead >= 0.5) | dome | 522 | +0.65 (+1.7) | 1.045 | 79.8 | 8.93 | 6.88 | 51.0% |
| Lead RB (om_lead >= 0.5) | open (thin) | 80 | +1.02 (+1.2) | 1.072 | 62.3 | 7.89 | 6.26 | 58.8% |
| Lead RB (om_lead >= 0.5) | outdoors | 1858 | -0.16 (-0.9) | 0.988 | 66.7 | 8.17 | 6.36 | 50.4% |
| Other RB | closed | 680 | -0.14 (-0.7) | 0.973 | 24.1 | 4.91 | 3.46 | 46.9% |
| Other RB | dome | 907 | -0.24 (-1.5) | 0.956 | 25.4 | 5.04 | 3.58 | 45.3% |
| Other RB | open (thin) | 136 | +0.60 (+1.1) | 1.104 | 39.6 | 6.29 | 4.46 | 50.0% |
| Other RB | outdoors | 3435 | +0.09 (+1.0) | 1.016 | 27.4 | 5.24 | 3.75 | 47.3% |
| All RB | closed | 1029 | +0.21 (+1.0) | 1.025 | 47.7 | 6.91 | 4.67 | 48.9% |
| All RB | dome | 1429 | +0.09 (+0.5) | 1.010 | 45.3 | 6.73 | 4.78 | 47.4% |
| All RB | open (thin) | 216 | +0.75 (+1.7) | 1.085 | 48.0 | 6.93 | 5.12 | 53.2% |
| All RB | outdoors | 5293 | -0.00 (-0.0) | 1.000 | 41.2 | 6.42 | 4.66 | 48.4% |
| TE | closed | 1046 | -0.14 (-1.1) | 0.969 | 18.7 | 4.32 | 2.98 | 42.5% |
| TE | dome | 1467 | +0.07 (+0.5) | 1.015 | 25.6 | 5.06 | 3.37 | 43.8% |
| TE | open (thin) | 240 | +0.43 (+1.4) | 1.097 | 21.6 | 4.65 | 3.20 | 49.2% |
| TE | outdoors | 5331 | +0.07 (+1.2) | 1.017 | 20.3 | 4.50 | 3.04 | 44.2% |
| WR | closed | 1683 | +0.09 (+0.6) | 1.011 | 44.6 | 6.68 | 4.73 | 50.8% |
| WR | dome | 2441 | -0.04 (-0.3) | 0.995 | 44.7 | 6.69 | 4.92 | 49.7% |
| WR | open | 363 | +0.00 (+0.0) | 1.001 | 37.5 | 6.13 | 4.54 | 49.3% |
| WR | outdoors | 8992 | -0.11 (-1.8) | 0.985 | 39.6 | 6.29 | 4.56 | 47.5% |

### Raw numbers by season, the four role cells (indoor against outdoor)

| Cell | Season | Indoor rows | Indoor leftover (z) | Indoor points / mean | Indoor RMSE | Indoor MAE | Indoor above median | Outdoor rows | Outdoor leftover | Outdoor points / mean | Outdoor RMSE | Outdoor MAE | Outdoor above median | Dome leftover [rows] | Closed leftover [rows] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lead RB (om_lead >= 0.5) | 2021 | 136 | +0.23 (+0.3) | 1.016 | 9.27 | 7.32 | 49.3% | 337 | +0.17 | 1.012 | 8.56 | 6.60 | 53.7% | +0.21 [84] | +0.25 [52] |
| Lead RB (om_lead >= 0.5) | 2022 | 148 | +1.03 (+1.4) | 1.073 | 9.21 | 7.17 | 51.3% | 339 | -0.47 | 0.965 | 8.03 | 6.18 | 50.7% | +1.45 [95] | +0.28 [53] |
| Lead RB (om_lead >= 0.5) | 2023 | 146 | +0.34 (+0.6) | 1.026 | 7.41 | 5.88 | 53.4% | 351 | +0.81 | 1.062 | 8.19 | 6.48 | 54.1% | +0.25 [89] | +0.49 [57] |
| Lead RB (om_lead >= 0.5) | 2024 | 170 | +1.38 (+2.0) | 1.094 | 9.23 | 6.67 | 54.1% | 319 | -0.72 | 0.950 | 7.41 | 6.14 | 48.0% | +0.74 [92] | +2.14 [78] |
| Lead RB (om_lead >= 0.5) | 2025 | 158 | +0.53 (+0.7) | 1.035 | 10.22 | 7.38 | 52.5% | 320 | -0.29 | 0.980 | 8.79 | 6.56 | 47.5% | +0.01 [89] | +1.20 [69] |
| Lead RB (om_lead >= 0.5) | 2026 | 113 | +0.87 (+0.9) | 1.056 | 9.89 | 7.30 | 47.8% | 272 | -0.28 | 0.980 | 7.79 | 6.11 | 49.6% | +1.26 [73] | +0.15 [40] |
| Other RB | 2021 | 244 | -0.28 (-0.8) | 0.955 | 5.83 | 4.32 | 46.3% | 653 | +0.01 | 1.001 | 5.96 | 4.32 | 46.2% | -0.08 [147] | -0.58 [97] |
| Other RB | 2022 | 293 | -0.32 (-1.1) | 0.936 | 5.12 | 3.68 | 43.7% | 663 | -0.15 | 0.972 | 5.20 | 3.79 | 46.6% | -0.60 [178] | +0.12 [115] |
| Other RB | 2023 | 267 | -0.62 (-2.6) | 0.865 | 3.89 | 2.78 | 42.3% | 602 | -0.16 | 0.969 | 4.75 | 3.40 | 42.7% | -0.62 [163] | -0.62 [104] |
| Other RB | 2024 | 294 | -0.09 (-0.3) | 0.981 | 4.95 | 3.38 | 44.6% | 556 | +0.15 | 1.029 | 5.04 | 3.60 | 48.4% | +0.21 [146] | -0.39 [148] |
| Other RB | 2025 | 295 | -0.02 (-0.1) | 0.996 | 4.80 | 3.48 | 49.8% | 607 | +0.66 | 1.123 | 5.54 | 3.80 | 51.6% | -0.44 [144] | +0.37 [151] |
| Other RB | 2026 | 194 | +0.25 (+0.6) | 1.042 | 5.30 | 3.63 | 50.5% | 490 | +0.18 | 1.031 | 4.96 | 3.64 | 49.4% | +0.27 [129] | +0.20 [65] |
| WR | 2021 | 672 | -0.01 (-0.0) | 0.999 | 6.67 | 5.07 | 49.4% | 1703 | -0.28 | 0.964 | 6.38 | 4.68 | 46.2% | +0.03 [416] | -0.08 [256] |
| WR | 2022 | 643 | -0.51 (-2.1) | 0.941 | 6.39 | 4.87 | 47.7% | 1597 | -0.20 | 0.974 | 6.49 | 4.71 | 45.9% | -0.24 [406] | -0.99 [237] |
| WR | 2023 | 711 | +0.20 (+0.7) | 1.025 | 7.03 | 4.83 | 50.3% | 1696 | -0.00 | 1.000 | 6.11 | 4.36 | 49.1% | +0.07 [439] | +0.40 [272] |
| WR | 2024 | 782 | +0.14 (+0.6) | 1.017 | 6.59 | 4.68 | 52.7% | 1504 | +0.07 | 1.009 | 6.52 | 4.67 | 47.8% | +0.54 [418] | -0.32 [364] |
| WR | 2025 | 781 | +0.04 (+0.2) | 1.005 | 6.49 | 4.73 | 51.0% | 1523 | -0.35 | 0.954 | 5.93 | 4.35 | 46.9% | -0.47 [416] | +0.63 [365] |
| WR | 2026 | 535 | +0.21 (+0.7) | 1.025 | 6.99 | 4.96 | 49.0% | 1332 | +0.14 | 1.019 | 6.24 | 4.62 | 50.1% | -0.23 [346] | +1.00 [189] |
| TE | 2021 | 388 | +0.10 (+0.4) | 1.020 | 4.97 | 3.47 | 41.2% | 949 | -0.12 | 0.975 | 4.60 | 3.15 | 44.7% | +0.32 [238] | -0.26 [150] |
| TE | 2022 | 416 | -0.01 (-0.0) | 0.998 | 4.93 | 3.11 | 45.4% | 995 | -0.01 | 0.998 | 4.52 | 2.99 | 41.8% | +0.07 [251] | -0.13 [165] |
| TE | 2023 | 403 | +0.33 (+1.5) | 1.071 | 4.79 | 3.35 | 48.1% | 925 | +0.09 | 1.021 | 4.26 | 2.89 | 45.5% | +0.25 [246] | +0.47 [157] |
| TE | 2024 | 485 | -0.35 (-1.6) | 0.923 | 4.58 | 3.06 | 40.6% | 900 | +0.40 | 1.091 | 4.53 | 3.10 | 46.3% | -0.12 [261] | -0.61 [224] |
| TE | 2025 | 476 | +0.16 (+0.7) | 1.034 | 4.72 | 3.05 | 45.0% | 944 | +0.07 | 1.015 | 4.68 | 3.13 | 45.1% | +0.11 [248] | +0.21 [228] |
| TE | 2026 | 345 | -0.33 (-1.3) | 0.931 | 4.62 | 3.29 | 38.6% | 858 | +0.13 | 1.030 | 4.44 | 2.99 | 43.0% | -0.19 [223] | -0.57 [122] |

Every lead-back season cell and most dome/closed season cells are thin (under 300 rows); they are shown for the sign only. Group cells (all RB, all three) by season are in the gate file.

## The frame

- **Matrices:** own_model FIELDS_VERSION 21, read in place: `/tmp/claude-0/s/411218860976/scratchpad/wrcarry_on/arms/WRC21/.cache/blend/mat` (`mat_RB.npz`, `mat_WR.npz`, `mat_TE.npz`).
- **Walk-forward series:** `git show ca55a27d:wf/<POS>.json.gz` (origin/blend-train, "Blend exports as of 2026 week 16"; inputs.fields 21 at all three), copied to scratch.
- **Champion mean:** the series carries no champion-mean series and no `champ_mean_<pos>.npy` exists on this machine, so it was computed: `champcheck.champ_mean`'s method (own_model's ridge fit, QB layer kept, no median pass, weekly walk-forward) on the version 21 matrices, arrays kept in scratch only. No row lacks it.
- **Served mean:** `blend_model.from_members`: v = the rank recipe's unshifted value where it differs from the rank-free one, else the rank-free one; mean = max(v + champion mean − champion median, 0), leaned to the champion mean by `lean_weight_for` (the same weights as the served median's lean).
- **Not rebuilt:** triggered recency (a live layer on both numbers) and the live export of each week. The high-line and back-out lifts touch the median only.
- **Roof:** nflverse `roof` from `.cache/games.csv`; indoor = dome or closed, outdoor = outdoors or open; no frame row has a blank roof.
- **Rows:** 2021 Week 2 on (the series has no Week 1), 2026 through Week 15.

| Position | Served rows | No champion mean | Unknown roof | Rows used | Median MAE | Mean MAE | Mean RMSE | Mean leftover | Points / mean | Sq. error: served mean | Sq. error: Base mean | Average lean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RB | 7967 | 0 | 0 | 7967 | 4.4476 | 4.6985 | 6.5533 | +0.063 | 1.0074 | 42.95 | 42.92 | 0.31 |
| TE | 8084 | 0 | 0 | 8084 | 2.9371 | 3.0946 | 4.5908 | +0.056 | 1.0126 | 21.08 | 21.48 | 0.09 |
| WR | 13479 | 0 | 0 | 13479 | 4.4535 | 4.6481 | 6.4081 | -0.073 | 0.9907 | 41.06 | 42.07 | 0.34 |

Mean leftover by season: RB 2021 +0.02 2022 -0.14 2023 +0.05 2024 +0.05 2025 +0.28 2026 +0.15; TE 2021 -0.06 2022 -0.01 2023 +0.16 2024 +0.13 2025 +0.10 2026 -0.00; WR 2021 -0.20 2022 -0.29 2023 +0.06 2024 +0.09 2025 -0.22 2026 +0.16.

### Sanity (checked before any cell was read; all hold)

- **RB served-median MAE 4.4476** (band 4.40-4.50; `reports/rb_split_on.md` 4.447). The RB frame's median equals the lead-backs frame row for row.
- **The lead-backs figure reproduces:** indoor lead backs, mean leftover given the MEDIAN number +0.8153 (z +2.29, 871 rows) against the reported +0.82 (z +2.3), with that report's own regression (wind flag, game clusters).
- **WR served-median MAE 4.4535** (`reports/wr_fix.md` 4.4517, `reports/wr_carry_on.md` 4.458-4.460, each on its own arm); **TE 2.9371** (`reports/share_split_r4_rebuild.md` 2.9372).
- **The served mean's own leftover is near 0:** RB +0.063, WR -0.073, TE +0.056 points. At RB the served mean's squared error is level with the Base model's mean (42.95 against 42.92); at WR and TE it is lower.
- **Live ledger check (done):** 27 RB/WR/TE player-weeks on the private ledger (the owner's roster, 2026 Weeks 12-15, `own_model: "blend"`), frozen `mean_pts` against the rebuilt mean: correlation 0.968, mean absolute difference 0.55 points (the medians differ by 0.61, the same size: the live export and layers, not the mean's construction). The mean sits 1.46 over the median on the ledger and 1.45 in the frame. A small sample; it checks the construction, nothing more.

## Owner decisions followed

- 23 Dec 2026, "We want to be correct as frequently as possible": miss size leads the Result; pick-right cannot move here.
- 24 Dec 2026, "2026 should not be the final call every time" and "Equal season, veto only if clearly worse (Recommended)": every table shows six seasons, 2026 as one of them.
- 22 Dec 2026, "Yes, continue with the stages. Ask me only for decisions needed": nothing here asks for a decision; no switch was touched.
- No decision in `reports/owner_decisions.jsonl` (79 lines, the worktree copy and origin/main identical) conflicts with the brief.
