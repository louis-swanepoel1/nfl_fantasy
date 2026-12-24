# Key-teammate cuts (spikes.KEY_SHARE, spikes.MATE_SHARE): round 2

Research only. Nothing live changed and no switch is on. Pre-registration: `reports/registry/key_share.jsonl` (`scripts/dev/keyshare/reg2.py`, ideas `key_share_cut_r2` and `mate_share_cut_r2`, one primary each: `nested_mean_net_lift`); rows: `reports/research_key_share/rows_r2.json.gz` (sha256 `8463f19072e4f28e...`, 6344 team-week-groups); scoring: `scripts/dev/keyshare/score.py r2`; every number: `reports/research_key_share.json` key `round2`. This file is written by `python3 scripts/dev/keyshare/score.py report2`.

**What is judged.** KEY_SHARE decides which out teammate makes Waivers surface up to 3 free agents from his group (key_mate_out) and adds the 'If X sits / plays' line. MATE_SHARE decides the 'teammate out' sign on a candidate. These are display triggers, so they are judged on what the flagged players did. Lift = actual fantasy points minus our number (the miss in points). Net lift = lift minus the no-sign baseline for the same position (players in team-weeks with no teammate out, s < 0.05), nested like the cut. Would-start hit = top-24 RB/WR or top-12 TE that week. Pick-right = share of close pairs (our numbers within 3.0 points) where the flagged player outscored the other one.

## Verdict

| Constant | Group | Today | Proposed | Pooled gain (net points a row) | SE | z | Targeted z | Seasons below z -2 | Path | Decision |
|---|---|---|---|---|---|---|---|---|---|---|
| KEY_SHARE | RB | 0.4 | 0.5 | +0.022 | 0.436 | +0.05 | +2.12 | none | sound | adopted behind a switch (off): 0.5 |
| KEY_SHARE | REC | 0.2 | 0.2 | -0.245 | 0.153 | -1.60 | +0.46 | none | refused | measured, stands |
| MATE_SHARE | RB | 0.3 | 0.5 | +0.229 | 0.465 | +0.49 | +0.71 | none | sound | adopted behind a switch (off): 0.5 |
| MATE_SHARE | REC | 0.15 | 0.275 | -0.447 | 0.225 | -1.99 | -4.81 | none | refused | measured, stands |

Both RB cuts pass the registered rule on the sound path only: the pooled gains are near zero (z well under 1), the walk-forward picks climb every season towards the top of the grid as the 60-row floor becomes reachable, and the in-sample optimum is 0.40 with a plateau over almost the whole grid. They go behind a switch that is off (`scripts/derived_keyshare.py`); a switch changes only on the owner's word. Both WR/TE cuts stand. Both controls (today's cut against itself) score exactly 0.

## KEY_SHARE: the flagged players (unit: the top 3 eligible players by our number per event)

### RB (carries): derived, today's 0.4, no sign

| Seasons | Row | Cut | n | Lift | Net lift | Would-start hit | Pick-right, close pairs (pairs) |
|---|---|---|---|---|---|---|---|
| **2021-26** | derived | walk-forward | 180 | +1.24 | +2.41 | 16.1% | 50.0% (2) |
| **2021-26** | today's | 0.4 | 136 | +1.42 | +2.07 | 14.7% | 66.7% (3) |
| **2021-26** | no sign | s < 0.05 | 3789 | +1.11 | +1.50 | 15.7% | 81.5% (27) |
| 2021 | derived | 0.225 | 74 | +1.15 | +3.75 | 20.3% | - |
| 2021 | today's | 0.4 | 38 | +0.26 | +2.85 | 13.2% | - |
| 2021 | no sign | s < 0.05 | 650 | +0.96 | +3.56 | 17.4% | 75.0% (4) |
| 2022-2023 (merged) | derived | 0.225, 0.425 | 71 | +0.77 | +1.20 | 9.9% | 50.0% (2) |
| 2022-2023 (merged) | today's | 0.4 | 43 | +0.93 | +1.18 | 11.6% | 66.7% (3) |
| 2022-2023 (merged) | no sign | s < 0.05 | 1399 | +0.85 | +1.14 | 14.3% | 85.7% (14) |
| 2024-2026 (merged) | derived | 0.45, 0.475, 0.5 | 35 | +2.37 | +2.02 | 20.0% | - |
| 2024-2026 (merged) | today's | 0.4 | 55 | +2.60 | +2.22 | 18.2% | - |
| 2024-2026 (merged) | no sign | s < 0.05 | 1740 | +1.37 | +1.01 | 16.1% | 77.8% (9) |

Seasons are 2021 to 2026; 2026 is one season among six. Merged rows hold seasons where the derived or today's row had under 30 players (rates n-weighted from the season values).

### REC (WR and TE targets): derived, today's 0.2, no sign

| Seasons | Row | Cut | n | Lift | Net lift | Would-start hit | Pick-right, close pairs (pairs) |
|---|---|---|---|---|---|---|---|
| **2021-26** | derived | walk-forward | 504 | +1.91 | +0.89 | 19.8% | 68.4% (217) |
| **2021-26** | today's | 0.2 | 423 | +1.96 | +0.96 | 19.1% | 61.6% (198) |
| **2021-26** | no sign | s < 0.05 | 5415 | +1.14 | +0.14 | 22.1% | 61.4% (1788) |
| 2021 | derived | 0.15 | 192 | +2.19 | +1.10 | 24.5% | 78.3% (83) |
| 2021 | today's | 0.2 | 66 | +2.21 | +1.14 | 24.2% | 65.4% (39) |
| 2021 | no sign | s < 0.05 | 803 | +0.73 | -0.34 | 22.2% | 62.7% (228) |
| 2022 | derived | 0.2 | 78 | +2.01 | +1.11 | 24.4% | 71.6% (44) |
| 2022 | today's | 0.2 | 78 | +2.01 | +1.11 | 24.4% | 71.6% (44) |
| 2022 | no sign | s < 0.05 | 924 | +1.01 | +0.12 | 22.6% | 58.7% (276) |
| 2023 | derived | 0.2 | 48 | +1.30 | +0.36 | 12.5% | 60.5% (19) |
| 2023 | today's | 0.2 | 48 | +1.30 | +0.36 | 12.5% | 60.5% (19) |
| 2023 | no sign | s < 0.05 | 1076 | +1.12 | +0.18 | 19.9% | 62.2% (380) |
| 2024 | derived | 0.2 | 99 | +2.44 | +1.47 | 17.2% | 57.3% (41) |
| 2024 | today's | 0.2 | 99 | +2.44 | +1.47 | 17.2% | 57.3% (41) |
| 2024 | no sign | s < 0.05 | 992 | +1.37 | +0.40 | 23.1% | 65.8% (310) |
| 2025 | derived | 0.25 | 36 | +0.58 | -0.48 | 13.9% | 66.7% (12) |
| 2025 | today's | 0.2 | 81 | +2.02 | +0.96 | 21.0% | 56.8% (37) |
| 2025 | no sign | s < 0.05 | 975 | +1.21 | +0.16 | 22.4% | 60.2% (352) |
| 2026 | derived | 0.2 | 51 | +1.17 | +0.08 | 11.8% | 50.0% (18) |
| 2026 | today's | 0.2 | 51 | +1.17 | +0.08 | 11.8% | 50.0% (18) |
| 2026 | no sign | s < 0.05 | 645 | +1.37 | +0.28 | 23.4% | 58.3% (242) |

Seasons are 2021 to 2026; 2026 is one season among six. Merged rows hold seasons where the derived or today's row had under 30 players (rates n-weighted from the season values).

### KEY_SHARE: verdict per group

- **KEY_SHARE RB: adopted behind a switch (off): 0.5.** Pooled gain +0.022 net points a row (SE 0.436, z +0.05, n 206); targeted rows (in one set only) +1.58 a row, z +2.12 (n 96). Season check: won or tied 6 of 6; seasons below z -2: none. protocol.verdict: adopts on the sound path (pooled gain not above 2 SE (z 0.05)). Registered rule (cut differs, pooled gain above 0, verdict adopts): adopt.
  - By season (derived minus today's, mean net lift): 2021 +0.89 (z +1.24, n 74), 2022 -0.10 (z -0.12, n 53), 2023 +0.11 (z +0.21, n 24), 2024 -0.93 (z -0.52, n 22), 2025 +0.13 (z +0.12, n 18), 2026 +0.03 (z +0.03, n 15).
  - Three readings. Walk-forward picks 2021..26: 0.225 0.225 0.425 0.45 0.475 0.5; proposed (the pick on 2020-25): **0.5**; pick on 2020-26: 0.5. Pooled optimum (2021-26, in-sample): **0.4**, team-season bootstrap interval 0.075 to 0.5. Plateau (within 1 SE of the best mean +0.73, SE 0.51): 0.05 to 0.475, centre **0.25**. Today's 0.4 is inside the interval and on the plateau.
  - Rows at the picked cut in each training window (minimum 60): 2021 86, 2022 160, 2023 69, 2024 69, 2025 73, 2026 61.
- **KEY_SHARE REC: measured, stands.** Pooled gain -0.245 net points a row (SE 0.153, z -1.60, n 549); targeted rows (in one set only) +0.25 a row, z +0.46 (n 171). Season check: won or tied 5 of 6; seasons below z -2: none. protocol.verdict: refuses (pooled worse beyond noise (z -1.6)). Registered rule (cut differs, pooled gain above 0, verdict adopts): no.
  - By season (derived minus today's, mean net lift): 2021 -0.03 (z -0.07, n 192), 2022 +0.00 (z +0.00, n 78), 2023 +0.00 (z +0.00, n 48), 2024 +0.00 (z +0.00, n 99), 2025 -1.44 (z -1.86, n 81), 2026 +0.00 (z +0.00, n 51).
  - Three readings. Walk-forward picks 2021..26: 0.15 0.2 0.2 0.2 0.25 0.2; proposed (the pick on 2020-25): **0.2**; pick on 2020-26: 0.175. Pooled optimum (2021-26, in-sample): **0.175**, team-season bootstrap interval 0.125 to 0.275. Plateau (within 1 SE of the best mean +1.03, SE 0.24): 0.125 to 0.225, centre **0.175**. Today's 0.2 is inside the interval and on the plateau.
  - Rows at the picked cut in each training window (minimum 100): 2021 134, 2022 129, 2023 207, 2024 255, 2025 126, 2026 435.

### KEY_SHARE RB: rows per grid cut (in-sample 2020-26 cap 0.5843)

| Cut | 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean net lift (2021-26) |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 812 | 166 | 152 | 136 | 115 | 107 | 136 | +0.57 |
| 0.075 | 673 | 140 | 118 | 117 | 96 | 88 | 114 | +0.64 |
| 0.1 | 550 | 113 | 98 | 97 | 76 | 77 | 89 | +0.64 |
| 0.125 | 478 | 99 | 89 | 82 | 67 | 72 | 69 | +0.62 |
| 0.15 | 428 | 92 | 80 | 76 | 57 | 64 | 59 | +0.63 |
| 0.175 | 398 | 87 | 72 | 75 | 57 | 53 | 54 | +0.60 |
| 0.2 | 369 | 83 | 65 | 70 | 52 | 47 | 52 | +0.61 |
| 0.225 | 316 | 74 | 53 | 57 | 45 | 42 | 45 | +0.61 |
| 0.25 | 283 | 68 | 42 | 55 | 42 | 39 | 37 | +0.67 |
| 0.275 | 255 | 61 | 40 | 46 | 42 | 32 | 34 | +0.57 |
| 0.3 | 233 | 53 | 35 | 41 | 40 | 31 | 33 | +0.62 |
| 0.325 | 201 | 47 | 28 | 36 | 31 | 30 | 29 | +0.45 |
| 0.35 | 173 | 43 | 24 | 29 | 30 | 24 | 23 | +0.58 |
| 0.375 | 150 | 40 | 20 | 26 | 25 | 20 | 19 | +0.66 |
| 0.4 (today) | 136 | 38 | 19 | 24 | 22 | 18 | 15 | +0.73 |
| 0.425 | 111 | 30 | 15 | 18 | 19 | 14 | 15 | +0.53 |
| 0.45 | 83 | 22 | 9 | 15 | 16 | 13 | 8 | +0.63 |
| 0.475 | 72 | 17 | 8 | 14 | 14 | 11 | 8 | +0.63 |
| 0.5 | 57 | 10 | 6 | 13 | 12 | 8 | 8 | +1.18 |

### KEY_SHARE REC: rows per grid cut (in-sample 2020-26 cap 0.2401)

| Cut | 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean net lift (2021-26) |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 2750 | 636 | 507 | 362 | 447 | 465 | 333 | +0.40 |
| 0.075 | 2213 | 501 | 399 | 287 | 378 | 384 | 264 | +0.50 |
| 0.1 | 1748 | 369 | 318 | 224 | 321 | 306 | 210 | +0.67 |
| 0.125 | 1310 | 267 | 252 | 155 | 264 | 222 | 150 | +0.82 |
| 0.15 | 939 | 192 | 177 | 102 | 207 | 156 | 105 | +0.91 |
| 0.175 | 660 | 129 | 117 | 78 | 153 | 117 | 66 | +1.03 |
| 0.2 (today) | 423 | 66 | 78 | 48 | 99 | 81 | 51 | +0.85 |
| 0.225 | 291 | 36 | 51 | 33 | 66 | 57 | 48 | +0.79 |
| 0.25 | 189 | 27 | 24 | 18 | 42 | 36 | 42 | +0.53 |
| 0.275 | 96 | 6 | 12 | 12 | 18 | 30 | 18 | +0.32 |
| 0.3 | 48 | 6 | 3 | 6 | 9 | 15 | 9 | +0.19 |
| 0.325 | 30 | 0 | 0 | 6 | 9 | 6 | 9 | +0.78 |
| 0.35 | 18 | 0 | 0 | 3 | 6 | 6 | 3 | +0.56 |
| 0.375 | 9 | 0 | 0 | 3 | 3 | 0 | 3 | +2.22 |
| 0.4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.425 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.45 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.475 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |

### KEY_SHARE: every variant

Pooled gain is each variant's walk-forward cut against today's, by the primary's difference of means. Only the primary can adopt.

| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Targeted z | Seasons below z -2 |
|---|---|---|---|---|---|---|---|---|
| nested_mean_net_lift (primary) | RB | 0.225 0.225 0.425 0.45 0.475 0.5 | 0.5 | +0.022 | 0.436 | +0.05 | +2.12 | none |
| sum_objective | RB | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 | -0.271 | 0.456 | -0.60 | +8.00 | none |
| r1_absence | RB | 0.175 0.25 0.2 0.075 0.2 0.45 | 0.45 | -0.205 | 0.535 | -0.38 | +2.98 | none |
| absent_any_dnp (not point in time) | RB | 0.225 0.425 0.45 0.5 0.5 0.5 | 0.5 | +0.212 | 0.420 | +0.50 | +1.85 | none |
| min_n half (30) | RB | 0.375 0.475 0.45 0.5 0.5 0.5 | 0.5 | -0.175 | 0.526 | -0.33 | -1.88 | 2022 (z -2.08) |
| min_n double (120) | RB | 0.15 0.225 0.225 0.2 0.375 0.425 | 0.425 | -0.234 | 0.319 | -0.73 | +4.71 | none |
| nested_mean_net_lift (primary) | REC | 0.15 0.2 0.2 0.2 0.25 0.2 | 0.2 | -0.245 | 0.153 | -1.60 | +0.46 | none |
| sum_objective | REC | 0.1 0.125 0.1 0.1 0.1 0.1 | 0.1 | -0.095 | 0.282 | -0.34 | +3.67 | none |
| r1_absence | REC | 0.1 0.175 0.2 0.2 0.225 0.175 | 0.175 | -0.139 | 0.233 | -0.60 | -0.27 | none |
| absent_any_dnp (not point in time) | REC | 0.175 0.2 0.2 0.25 0.25 0.275 | 0.275 | -0.449 | 0.268 | -1.67 | -0.76 | none |
| min_n half (50) | REC | 0.2 0.2 0.2 0.2 0.275 0.275 | 0.275 | -0.680 | 0.266 | -2.56 | -2.26 | none |
| min_n double (200) | REC | 0.1 0.175 0.2 0.2 0.2 0.2 | 0.2 | -0.149 | 0.111 | -1.34 | +0.85 | none |
| wr_te_split (WR) | REC | 0.1 0.175 0.2 0.2 0.225 0.175 | 0.175 | -0.194 | 0.207 | -0.94 | +0.81 | none |
| wr_te_split (TE) | REC | 0.05 0.125 0.15 0.15 0.15 0.15 | 0.15 | -0.481 | 0.491 | -0.98 | +0.99 | 2025 (z -2.16) |

wr_te_split: WR pooled optimum 0.175 (interval 0.125 to 0.25), TE 0.2 (interval 0.1 to 0.225); difference -0.025, SE 0.043, z -0.58: no separate value.

Controls: `today` scores exactly 0 in every season and pooled; `no_sign` rows are the lead tables' no-sign rows; `pooled_optimum` is in the three readings above.

## MATE_SHARE: the flagged players (unit: every eligible player)

### RB (carries): derived, today's 0.3, no sign

| Seasons | Row | Cut | n | Lift | Net lift | Would-start hit | Pick-right, close pairs (pairs) |
|---|---|---|---|---|---|---|---|
| **2021-26** | derived | walk-forward | 203 | +1.19 | +2.36 | 15.3% | 60.3% (4338) |
| **2021-26** | today's | 0.3 | 236 | +1.29 | +1.78 | 14.8% | 60.3% (5228) |
| **2021-26** | no sign | s < 0.05 | 3807 | +1.10 | +1.49 | 15.6% | 62.5% (39161) |
| 2021 | derived | 0.2 | 83 | +1.30 | +3.87 | 20.5% | 56.6% (1489) |
| 2021 | today's | 0.3 | 53 | +0.82 | +3.38 | 15.1% | 56.6% (1002) |
| 2021 | no sign | s < 0.05 | 653 | +0.96 | +3.53 | 17.3% | 59.7% (5855) |
| 2022 | derived | 0.2 | 67 | +0.42 | +1.00 | 6.0% | 62.5% (1625) |
| 2022 | today's | 0.3 | 37 | +0.71 | +1.29 | 8.1% | 63.0% (953) |
| 2022 | no sign | s < 0.05 | 727 | +0.97 | +1.55 | 15.0% | 62.8% (7747) |
| 2023-2026 (merged) | derived | 0.425, 0.45, 0.475, 0.5 | 53 | +1.98 | +1.74 | 18.9% | 61.8% (1224) |
| 2023-2026 (merged) | today's | 0.3 | 146 | +1.61 | +1.33 | 16.4% | 60.6% (3273) |
| 2023-2026 (merged) | no sign | s < 0.05 | 2427 | +1.18 | +0.92 | 15.3% | 63.1% (25559) |

Seasons are 2021 to 2026; 2026 is one season among six. Merged rows hold seasons where the derived or today's row had under 30 players (rates n-weighted from the season values).

### REC (WR and TE targets): derived, today's 0.15, no sign

| Seasons | Row | Cut | n | Lift | Net lift | Would-start hit | Pick-right, close pairs (pairs) |
|---|---|---|---|---|---|---|---|
| **2021-26** | derived | walk-forward | 605 | +1.35 | +0.37 | 10.6% | 60.7% (18676) |
| **2021-26** | today's | 0.15 | 1827 | +1.60 | +0.61 | 12.5% | 60.5% (54801) |
| **2021-26** | no sign | s < 0.05 | 11252 | +1.00 | +0.03 | 12.2% | 60.0% (163933) |
| 2021 | derived | 0.2 | 132 | +1.99 | +0.89 | 15.2% | 59.2% (3172) |
| 2021 | today's | 0.15 | 377 | +1.71 | +0.59 | 13.8% | 58.9% (8827) |
| 2021 | no sign | s < 0.05 | 1643 | +0.70 | -0.41 | 12.5% | 58.9% (18346) |
| 2022 | derived | 0.225 | 97 | +1.12 | +0.22 | 11.3% | 61.7% (2691) |
| 2022 | today's | 0.15 | 339 | +1.52 | +0.61 | 11.8% | 61.8% (9852) |
| 2022 | no sign | s < 0.05 | 1874 | +0.94 | +0.02 | 12.9% | 60.6% (25028) |
| 2023 | derived | 0.2 | 97 | +0.98 | +0.04 | 6.2% | 60.9% (3528) |
| 2023 | today's | 0.15 | 200 | +1.62 | +0.69 | 11.0% | 60.9% (6911) |
| 2023 | no sign | s < 0.05 | 2248 | +1.03 | +0.10 | 10.7% | 59.7% (37521) |
| 2024 | derived | 0.2 | 182 | +1.56 | +0.61 | 10.4% | 61.9% (6133) |
| 2024 | today's | 0.15 | 385 | +1.67 | +0.72 | 13.0% | 61.1% (12402) |
| 2024 | no sign | s < 0.05 | 2057 | +1.06 | +0.11 | 12.5% | 60.4% (31901) |
| 2025 | derived | 0.275 | 61 | +0.91 | -0.05 | 6.6% | 57.9% (1866) |
| 2025 | today's | 0.15 | 312 | +1.55 | +0.58 | 11.5% | 60.1% (9944) |
| 2025 | no sign | s < 0.05 | 2061 | +1.07 | +0.10 | 12.1% | 60.3% (31113) |
| 2026 | derived | 0.275 | 36 | +0.23 | -0.75 | 11.1% | 60.7% (1286) |
| 2026 | today's | 0.15 | 214 | +1.44 | +0.46 | 13.1% | 59.9% (6865) |
| 2026 | no sign | s < 0.05 | 1369 | +1.23 | +0.24 | 12.9% | 59.5% (20024) |

Seasons are 2021 to 2026; 2026 is one season among six. Merged rows hold seasons where the derived or today's row had under 30 players (rates n-weighted from the season values).

### MATE_SHARE: verdict per group

- **MATE_SHARE RB: adopted behind a switch (off): 0.5.** Pooled gain +0.229 net points a row (SE 0.465, z +0.49, n 296); targeted rows (in one set only) +0.38 a row, z +0.71 (n 153). Season check: won or tied 6 of 6; seasons below z -2: none. protocol.verdict: adopts on the sound path (pooled gain not above 2 SE (z 0.49)). Registered rule (cut differs, pooled gain above 0, verdict adopts): adopt.
  - By season (derived minus today's, mean net lift): 2021 +0.48 (z +0.86, n 83), 2022 -0.29 (z -0.65, n 67), 2023 +0.74 (z +0.90, n 42), 2024 -0.11 (z -0.08, n 40), 2025 +0.53 (z +0.31, n 31), 2026 +0.03 (z +0.02, n 33).
  - Three readings. Walk-forward picks 2021..26: 0.2 0.2 0.425 0.45 0.475 0.5; proposed (the pick on 2020-25): **0.5**; pick on 2020-26: 0.5. Pooled optimum (2021-26, in-sample): **0.4**, team-season bootstrap interval 0.075 to 0.5. Plateau (within 1 SE of the best mean +0.71, SE 0.51): 0.05 to 0.475, centre **0.25**. Today's 0.3 is inside the interval and on the plateau.
  - Rows at the picked cut in each training window (minimum 60): 2021 97, 2022 180, 2023 70, 2024 69, 2025 73, 2026 61.
- **MATE_SHARE REC: measured, stands.** Pooled gain -0.447 net points a row (SE 0.225, z -1.99, n 1827); targeted rows (in one set only) -0.73 a row, z -4.81 (n 1222). Season check: won or tied 3 of 6; seasons below z -2: none. protocol.verdict: refuses (pooled worse beyond noise (z -1.99); worse on the rows it targets (z -4.81, n 1222)). Registered rule (cut differs, pooled gain above 0, verdict adopts): no.
  - By season (derived minus today's, mean net lift): 2021 +0.29 (z +0.94, n 377), 2022 -0.39 (z -0.93, n 339), 2023 -0.64 (z -1.31, n 200), 2024 -0.10 (z -0.35, n 385), 2025 -0.63 (z -1.31, n 312), 2026 -1.20 (z -1.21, n 214).
  - Three readings. Walk-forward picks 2021..26: 0.2 0.225 0.2 0.2 0.275 0.275; proposed (the pick on 2020-25): **0.275**; pick on 2020-26: 0.2. Pooled optimum (2021-26, in-sample): **0.175**, team-season bootstrap interval 0.125 to 0.3. Plateau (within 1 SE of the best mean +0.61, SE 0.14): 0.1 to 0.225, centre **0.15**. Today's 0.15 is inside the interval and on the plateau.
  - Rows at the picked cut in each training window (minimum 100): 2021 107, 2022 128, 2023 392, 2024 489, 2025 107, 2026 168.

### MATE_SHARE RB: rows per grid cut (in-sample 2020-26 cap 0.5843)

| Cut | 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean net lift (2021-26) |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 819 | 166 | 154 | 139 | 115 | 107 | 138 | +0.57 |
| 0.075 | 680 | 140 | 120 | 120 | 96 | 88 | 116 | +0.63 |
| 0.1 | 554 | 113 | 100 | 99 | 76 | 77 | 89 | +0.64 |
| 0.125 | 482 | 99 | 91 | 84 | 67 | 72 | 69 | +0.62 |
| 0.15 | 432 | 92 | 82 | 78 | 57 | 64 | 59 | +0.62 |
| 0.175 | 402 | 87 | 74 | 77 | 57 | 53 | 54 | +0.60 |
| 0.2 | 373 | 83 | 67 | 72 | 52 | 47 | 52 | +0.60 |
| 0.225 | 319 | 74 | 55 | 58 | 45 | 42 | 45 | +0.61 |
| 0.25 | 286 | 68 | 44 | 56 | 42 | 39 | 37 | +0.67 |
| 0.275 | 258 | 61 | 42 | 47 | 42 | 32 | 34 | +0.56 |
| 0.3 (today) | 236 | 53 | 37 | 42 | 40 | 31 | 33 | +0.61 |
| 0.325 | 204 | 47 | 30 | 37 | 31 | 30 | 29 | +0.44 |
| 0.35 | 175 | 43 | 25 | 30 | 30 | 24 | 23 | +0.57 |
| 0.375 | 152 | 40 | 21 | 27 | 25 | 20 | 19 | +0.64 |
| 0.4 | 138 | 38 | 20 | 25 | 22 | 18 | 15 | +0.71 |
| 0.425 | 112 | 30 | 16 | 18 | 19 | 14 | 15 | +0.52 |
| 0.45 | 83 | 22 | 9 | 15 | 16 | 13 | 8 | +0.64 |
| 0.475 | 72 | 17 | 8 | 14 | 14 | 11 | 8 | +0.63 |
| 0.5 | 57 | 10 | 6 | 13 | 12 | 8 | 8 | +1.19 |

### MATE_SHARE REC: rows per grid cut (in-sample 2020-26 cap 0.2401)

| Cut | 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mean net lift (2021-26) |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 5479 | 1299 | 1013 | 718 | 861 | 919 | 669 | +0.33 |
| 0.075 | 4367 | 1009 | 788 | 563 | 721 | 755 | 531 | +0.39 |
| 0.1 | 3424 | 732 | 624 | 441 | 608 | 600 | 419 | +0.51 |
| 0.125 | 2564 | 532 | 489 | 302 | 499 | 439 | 303 | +0.60 |
| 0.15 (today) | 1827 | 377 | 339 | 200 | 385 | 312 | 214 | +0.58 |
| 0.175 | 1282 | 253 | 225 | 151 | 285 | 232 | 136 | +0.61 |
| 0.2 | 829 | 132 | 153 | 97 | 182 | 165 | 100 | +0.53 |
| 0.225 | 572 | 74 | 97 | 67 | 121 | 118 | 95 | +0.51 |
| 0.25 | 359 | 53 | 41 | 34 | 78 | 73 | 80 | +0.37 |
| 0.275 | 185 | 14 | 20 | 23 | 31 | 61 | 36 | +0.38 |
| 0.3 | 93 | 14 | 4 | 10 | 17 | 32 | 16 | +0.65 |
| 0.325 | 53 | 0 | 0 | 10 | 17 | 10 | 16 | +1.04 |
| 0.35 | 30 | 0 | 0 | 4 | 11 | 10 | 5 | +0.82 |
| 0.375 | 15 | 0 | 0 | 4 | 6 | 0 | 5 | +1.82 |
| 0.4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.425 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.45 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.475 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| 0.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |

### MATE_SHARE: every variant

Pooled gain is each variant's walk-forward cut against today's, by the primary's difference of means. Only the primary can adopt.

| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Targeted z | Seasons below z -2 |
|---|---|---|---|---|---|---|---|---|
| nested_mean_net_lift (primary) | RB | 0.2 0.2 0.425 0.45 0.475 0.5 | 0.5 | +0.229 | 0.465 | +0.49 | +0.71 | none |
| sum_objective | RB | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 | -0.067 | 0.294 | -0.23 | +7.58 | 2024 (z -2.01) |
| nested_mean_net_lift (primary) | REC | 0.2 0.225 0.2 0.2 0.275 0.275 | 0.275 | -0.447 | 0.225 | -1.99 | -4.81 | none |
| sum_objective | REC | 0.1 0.05 0.1 0.05 0.05 0.05 | 0.05 | -0.147 | 0.103 | -1.43 | +3.03 | none |

Controls: `today` scores exactly 0 in every season and pooled; `no_sign` rows are the lead tables' no-sign rows; `pooled_optimum` is in the three readings above.

## Absences the reserve-list rule added

Absent = matrix row expected out (Doubtful counts with Out), or no matrix row on the team (round 1), or the week's nflverse roster status RES, or the injury report's game status Out/Doubtful. Counts by class (team-week absences; first class that fires):

| Group | Share | out_row | no_row | res_roster (added) | out_report (added) | dnp_row (not counted) |
|---|---|---|---|---|---|---|
| RB | all | 438 | 128 | 297 | 0 | 428 |
| RB | >= 0.10 | 356 | 43 | 224 | 0 | 272 |
| REC | all | 851 | 30 | 405 | 0 | 398 |
| REC | >= 0.10 | 507 | 13 | 226 | 0 | 188 |

Events (team-week-groups with an absent share s at or over the bar), round-1 rule then round-2 rule: RB s >= 0.05: 531 to 771, s >= 0.10: 378 to 566; REC s >= 0.05: 776 to 1072, s >= 0.10: 487 to 675. The roster RES rule adds 450 absences at share 0.10+ (RB 224, REC 226): exactly round 1's missed did-not-play absences on RES. The report leg adds none: every Out/Doubtful game status already sat on an expected-out matrix row. Did-not-play rows left uncounted at 0.10+ (gameday INA, DEV, CUT are not absences): RB INA 196, DEV 25, no status 20, ACT 18, CUT 11, RSR 1, TRC 1; REC INA 166, ACT 11, RSR 4, no status 3, CUT 3, DEV 1.

## The nested 75th-percentile caps

A flagged player must not be his team's top-1 by prior-4 share among those present, and his prior share must be under the 75th percentile of weekly starters' prior share (top-24 RB/WR, top-12 TE) in the training seasons.

| Group | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2020-26 |
|---|---|---|---|---|---|---|---|
| RB | 0.5371 | 0.5455 | 0.5639 | 0.5645 | 0.5714 | 0.5787 | 0.5843 |
| REC | 0.2327 | 0.2317 | 0.2349 | 0.2408 | 0.2404 | 0.2405 | 0.2401 |

## What should the key_mate_out list be for?

Recommendation: **a 'beats his number' list**, WR/TE first, kept folded, and not a start list or a stash list. Round 2 repeats round 1 on starters. At today's WR/TE cut the surfaced players would have started 19.1% of the time (n 423), against 22.1% for the same kind of player with no teammate out. At the derived cut it is 19.8%. RB: 14.7% at today's cut (n 136) against 15.7%. So the list does not find starters. What holds is the miss. They beat our number by +1.96 points at today's WR/TE cut, against +1.14 with no sign, which is +0.83 a row. RB: +1.42 against +1.11 (+0.30, on only 136 rows). Round 1's rise in pick-right (63% to 70%) does not come back under the new stand-in. At today's WR/TE cut pick-right is 61.6% (198 pairs), against 61.4% (1788 pairs) with no sign. The derived cut's 68.4% (217 pairs) comes from the two seasons it served a different cut (2021, 2025). RB has too few pairs to read. A stash list would need hit rates in later weeks, which we did not measure, and this week's rate is already below no sign. Dropping it would throw away a steady gap of about 0.8 points a row. That gap also means our number misses part of the teammate-out effect for these players. The standing rule is to improve our number, so the gap is a model-input test (a backlog note for the chief of staff), and the list should say 'likely to beat his number', never 'start'. What would change my mind: if a model input closes the gap (lift no better than no sign), drop the list. If later-week hit rates for these players beat no sign, make it a stash list. This is a recommendation only; the chief of staff decides with the owner.

## What changed from round 1 and why

- **Objective.** Round 1 summed the net lift, which rewards volume. Round 2 picks the cut with the best mean net lift per flagged row, with a minimum of 100 (WR/TE) or 60 (RB) flagged rows in the pooled training window at that cut. With a minimum n there is no edge rule: 0.05 or 0.50 could win.
- **Absences.** A teammate on the week's roster as RES (reserve list) or with an injury-report game status Out/Doubtful now counts as out even when his matrix row is clean.
- **Free-agent stand-in.** Round 1 took players below the team's top 2, which never counted the second back. Round 2 takes anyone not the team's top-1 present and under the starters' 75th-percentile share (nested).
- **Grid** 0.05 to 0.50 by 0.025 (19 values); the no-sign baseline is now s < 0.05 (was 0.10).
- **Comparison** is a difference of means (derived cut minus today's), not a per-row sum, because the objective is a mean.

Readings the scorer took where the registration is silent:

- Each season's comparison bootstraps the group's team-weeks (season, week, team: the team-game for one group) within the season, 1,000 resamples, seed 20261224 per comparison; a resample in which either set is empty is dropped (boot_used says how many were kept).
- A season whose derived cut equals today's cut scores gain 0, SE 0, z 0 (a tie, as the control).
- Pooled optimum: in-sample, 2020-26 cap and 2020-26 no-sign baseline held fixed; the curve and the minimum n read on 2021-26 surfaced rows; the bootstrap resamples team-seasons (season, team), the pick re-made with the minimum n in each resample (resamples with no eligible cut dropped); interval = 2.5th and 97.5th percentiles (nearest rank) of the picks; plateau = eligible grid values whose mean is within 1 SE of the best mean, SE = the bootstrap SD of the mean at the best cut; centre = their median, lower of two middles.
- Lead table: pooled = row-pooled over 2021-26, each season at its own served cut with its own nested cap and baseline. Net lift = lift minus that season's nested no-sign baseline by position.
- Pick-right (KEY): each surfaced row against each non-surfaced eligible row of the same position and team-week (rank 4+ by our number), events with s >= the cut; no sign: the same pairing in team-weeks with s < 0.05.
- Pick-right (MATE): every eligible row is surfaced, so each sign row (s >= the cut) is paired with each same-position no-sign eligible row (s < 0.05) of the same season and week on other teams; no sign = pairs of no-sign eligible rows of the same position and week from different teams.
- sum_objective and min_n_half_double are compared with today's cut by the primary's difference of means, so their gains read on the same scale; sum_objective has no minimum n (round 1's objective), same grid, same tie rule, no edge rule.
- wr_te_split: surfaced = the top 3 of all REC eligible rows (position not used in the ranking), then split by the surfaced player's position; each position's nested pick has the minimum n 100; separate only if the pooled optima differ by more than 2 SE of the paired bootstrap difference (same team-season draws).
- r1_absence and absent_any_dnp use the pack's s_known_r1 / share_rank_r1 and s_any / share_rank_any, with the same nested starters' cap (the cap does not depend on the absence rule).
- The verdict's 2-SE path is closed (protocol.pooled needs an error base; mae_a/mae_b are 0 for a display cut, as round 1); small-win and sound paths stay open.

## Switch module (nothing switched on)

`scripts/derived_keyshare.py` holds the passing values with `ON = frozenset()`: KEY_SHARE RB 0.5, MATE_SHARE RB 0.5; WR and TE have no derived value. `key_share(pos)` and `mate_share(pos)` return spikes' own constant while ON is empty (`tests/test_derived_keyshare.py`). `scripts/spikes.py` is not wired to it. Pointing the reads of `spikes.KEY_SHARE` / `spikes.MATE_SHARE` at these helpers is the chief of staff's switch-on step, on the owner's word. Round 1's wiring note lists the other readers of KEY_SHARE (`with_without`, `good_stash`, `go_for_it`, and `blend_model.TRIG_KEY_*`, a Blend input that would need a `FIELDS_VERSION` bump and a `blend-train` rebuild); they are not covered by this module. The test should be added to `board.yml`'s OFFLINE_TESTS. Given z 0.05 and 0.49 and a plateau over almost the whole grid, the report's reading is that switching on buys nothing measurable.

## Limits

- Our number exists for played rows only, so lift and pick-right read players who played.
- The free-agent stand-in is a share-rank proxy, not real league rosters.
- RES is the week's roster status; gameday INA is not counted as an absence.
- RB events are few: under 30 flagged rows in most seasons at the cuts near today's, and pick-right for KEY RB rests on a handful of pairs.
- The verdict's 2-SE path is closed: a display cut has no error base.

# Round 1 (superseded set-up, kept as run)

# Key-teammate cut (spikes.KEY_SHARE): derived from data

Research only. Nothing live changed, no switch added. Pre-registration: `reports/registry/key_share.jsonl`
(`scripts/dev/keyshare/reg.py`); rows: `reports/research_key_share/rows.json.gz` (sha256 `344930dc59d8f5a3...`);
scoring: `scripts/dev/keyshare/score.py`; every number: `reports/research_key_share.json`.

**What is judged.** KEY_SHARE decides which out teammate makes Waivers surface up to 3 free agents from his group.
So the test is what those surfaced players did: how often they would have started in a 12-team PPR lineup (hit:
top-24 RB/WR, top-12 TE that week) and how far they beat our number for them (lift = actual minus our number, the
miss in fantasy points). "Net lift" takes off what the same kind of player does with no teammate out.

### RB: surfaced players at today's cut (0.4) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021-26 (merged) | 0.05, 0.5, 0.7 | 31 | 6.5% | +0.02 | +0.27 | 57 | 10.5% | +0.42 | +1.62 |
| **2021-26** | walk-forward | 31 | 6.5% | +0.02 | +0.27 | 57 | 10.5% | +0.42 | +1.62 |

Rows per season (today / derived): 2021 10/49, 2022 4/3, 2023 5/0, 2024 4/0, 2025 3/2, 2026 5/3.

### REC: surfaced players at today's cut (0.2) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021-22 (merged) | 0.05 | 82 | 12.2% | +1.80 | +0.86 | 790 | 14.4% | +1.35 | +0.40 |
| 2023 | 0.05 | 36 | 5.6% | +1.55 | +0.61 | 277 | 14.4% | +1.71 | +0.76 |
| 2024 | 0.05 | 79 | 10.1% | +1.03 | +0.05 | 334 | 14.1% | +2.09 | +1.13 |
| 2025 | 0.05 | 54 | 7.4% | +1.66 | +0.64 | 367 | 11.7% | +1.08 | +0.06 |
| 2026 | 0.05 | 39 | 15.4% | +1.75 | +0.73 | 236 | 14.8% | +1.14 | +0.11 |
| **2021-26** | walk-forward | 290 | 10.3% | +1.53 | +0.55 | 2004 | 13.9% | +1.45 | +0.47 |

Rows per season (today / derived): 2021 26/366, 2022 56/424, 2023 36/277, 2024 79/334, 2025 54/367, 2026 39/236.

Columns: n = surfaced player-weeks. "Derived" is the cut each season would have been served walk-forward (picked on
the seasons before it). Seasons with under 30 rows on either side are merged with their neighbours; RB has so few
rows that all six seasons merge into one line.

## Verdict

- **RB (carry share): thin, not derivable for this group: today's cut stands.** 171 surfaced rows in seven seasons at a
  share of 0.10 or more (the bar is about 300), 31 at today's 0.40. The walk-forward pick moved between
  0.05, 0.5 and 0.7 from season to season. Pooled gain against today's cut +0.259 points a row
  (SE 0.130, z +1.99), nearly all of it from 2021, when the pick came from 2020 alone.
  The registered rule on its own would pass (better pooled, no season under z -2, `protocol.verdict` path
  "sound"), but a thin group gets no value of its own and carries and targets share no pooled value to
  borrow. Today's 0.40 stays. What would make it derivable: real weekly rosters (who was in fact a free agent), so
  the team's second back counts as a candidate; with the share-rank proxy he never does, and he is the player
  this sign is about.
- **REC (WR and TE, target share): measured, stands: the pick is the extended grid's edge, which is never an answer.** The data points
  lower than today's 0.20: pooled gain +0.388 points a row (SE 0.123, z +3.15), no season
  under z -2, `protocol.verdict` path "small win". But every season's pick is 0.05, the floor of the row pack
  (an absent teammate needs a 0.05 share to be in it), so the curve never turns down inside the data. The
  registration says a grid edge is never the answer, so no value is adopted and no switch module is written.
  What would make it derivable: rebuild the pack with absent teammates under 0.05 (`rows.MIN_SHARE` to 0), register
  a new primary on a grid from 0.0, and score again. The useful reading meanwhile is the plateau: 0.05 to 0.125.

Season by season, gain in net points per row against today's cut (2026 is one season among six):
- RB: 2021 +1.814 (z +2.6, 39 of 49 rows change), 2022 -0.006 (z -1.0, 1 of 45 rows change), 2023 +0.075 (z +1.0, 5 of 37 rows change), 2024 -0.401 (z -1.1, 4 of 24 rows change), 2025 +0.043 (z +1.0, 1 of 20 rows change), 2026 +0.028 (z +1.0, 2 of 44 rows change).
- REC: 2021 -0.003 (z -0.0, 340 of 366 rows change), 2022 +0.583 (z +2.0, 368 of 424 rows change), 2023 +0.680 (z +1.9, 241 of 277 rows change), 2024 +1.115 (z +4.0, 255 of 334 rows change), 2025 -0.036 (z -0.1, 313 of 367 rows change), 2026 -0.011 (z -0.0, 197 of 236 rows change).

Rows the change targets (in at one cut, out at the other), pooled: RB +1.61 (z +2.37, n 52);
REC +0.46 (z +3.22, n 1714).

## Lift and hit by share cell (2021-26, surfaced rows)

Cells are 0.025 wide; neighbours under 30 rows are merged and marked. Net lift uses the 2020-26 baseline.

**RB**

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 42 | 9.5% | +0.77 | +0.15 |
| 0.075-0.100 | 41 | 12.2% | +1.41 | +0.79 |
| 0.100-0.175 (merged) | 34 | 2.9% | -0.17 | -0.79 |
| 0.175-0.250 (merged) | 31 | 6.5% | +0.42 | -0.20 |
| 0.250-0.350 (merged) | 33 | 9.1% | +0.71 | +0.08 |
| 0.350+ (merged) | 38 | 7.9% | +0.34 | -0.28 |

**REC**

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 418 | 13.6% | +1.18 | +0.12 |
| 0.075-0.100 | 314 | 14.6% | +1.15 | +0.09 |
| 0.100-0.125 | 321 | 13.7% | +1.25 | +0.18 |
| 0.125-0.150 | 277 | 17.0% | +2.02 | +0.96 |
| 0.150-0.175 | 222 | 14.9% | +1.52 | +0.47 |
| 0.175-0.200 | 162 | 13.6% | +1.93 | +0.87 |
| 0.200-0.225 | 98 | 13.3% | +1.48 | +0.42 |
| 0.225-0.250 | 57 | 8.8% | +1.99 | +0.92 |
| 0.250-0.275 | 61 | 11.5% | +1.64 | +0.57 |
| 0.275-0.300 | 38 | 5.3% | +0.75 | -0.31 |
| 0.300+ (merged) | 36 | 8.3% | +1.56 | +0.51 |

For REC the lift over the no-sign baseline is small from 0.05 to 0.125 (about +0.1 a row) and clear from 0.125 up
(+0.4 to +1.0), apart from one cell at 0.275. For RB no cell stands clear of zero.

### The same, cumulative (every event at or above the cut)

**RB**

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 219 | 8.2% | +0.61 | -0.01 | -2.7 |
| 0.075 | 177 | 7.9% | +0.57 | -0.05 | -8.9 |
| 0.1 | 136 | 6.6% | +0.32 | -0.30 | -41.1 |
| 0.125 | 121 | 7.4% | +0.39 | -0.24 | -29.0 |
| 0.15 | 108 | 7.4% | +0.42 | -0.20 | -21.8 |
| 0.175 | 102 | 7.8% | +0.48 | -0.14 | -14.2 |
| 0.2 | 94 | 8.5% | +0.58 | -0.04 | -3.7 |
| 0.225 | 82 | 8.5% | +0.45 | -0.18 | -14.5 |
| 0.25 | 71 | 8.5% | +0.51 | -0.11 | -8.0 |
| 0.275 | 65 | 7.7% | +0.40 | -0.23 | -14.9 |
| 0.3 | 59 | 6.8% | +0.49 | -0.13 | -7.7 |
| 0.325 | 49 | 6.1% | +0.07 | -0.56 | -27.3 |
| 0.35 | 38 | 7.9% | +0.34 | -0.28 | -10.8 |
| 0.375 | 34 | 8.8% | +0.54 | -0.09 | -2.9 |
| 0.4 | 31 | 6.5% | +0.02 | -0.61 | -18.8 |
| 0.425 | 26 | under 30 rows | - | - | -8.6 |
| 0.45 | 19 | under 30 rows | - | - | -1.7 |
| 0.475 | 17 | under 30 rows | - | - | -1.7 |
| 0.5 | 12 | under 30 rows | - | - | +8.9 |
| 0.55 | 8 | under 30 rows | - | - | +7.1 |
| 0.6 | 5 | under 30 rows | - | - | +3.6 |

**REC**

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 2004 | 13.9% | +1.45 | +0.39 | +778.3 |
| 0.075 | 1586 | 14.0% | +1.52 | +0.46 | +730.2 |
| 0.1 | 1272 | 13.8% | +1.61 | +0.55 | +702.3 |
| 0.125 | 951 | 13.9% | +1.74 | +0.68 | +643.8 |
| 0.15 | 674 | 12.6% | +1.62 | +0.56 | +378.6 |
| 0.175 | 452 | 11.5% | +1.67 | +0.61 | +275.5 |
| 0.2 | 290 | 10.3% | +1.53 | +0.46 | +134.2 |
| 0.225 | 192 | 8.8% | +1.55 | +0.49 | +93.3 |
| 0.25 | 135 | 8.9% | +1.37 | +0.30 | +41.0 |
| 0.275 | 74 | 6.8% | +1.14 | +0.08 | +6.2 |
| 0.3 | 36 | 8.3% | +1.56 | +0.51 | +18.2 |
| 0.325 | 21 | under 30 rows | - | - | +17.3 |
| 0.35 | 12 | under 30 rows | - | - | -7.6 |
| 0.375 | 6 | under 30 rows | - | - | -6.6 |

## The no-sign baseline

The same kind of player (top 3 free-agent proxies by our number) in team-weeks with no absent teammate of a 0.10
share or more. Our number is a median, so the mean lift is above zero even with no sign.

**RB**

| Seasons | RB: lift / hit / n |
|---|---|
| 2020 | -1.44 / 11.2% / 304 |
| 2021 | +0.91 / 8.9% / 395 |
| 2022 | +0.86 / 8.0% / 438 |
| 2023 | +0.87 / 7.0% / 372 |
| 2024 | +0.73 / 5.6% / 340 |
| 2025 | +0.93 / 7.1% / 381 |
| 2026 | +1.43 / 11.0% / 210 |
| **2020-26** | +0.62 / 8.2% / 2440 |

**REC**

| Seasons | TE: lift / hit / n | WR: lift / hit / n |
|---|---|---|
| 2020 | +0.95 / 16.7% / 406 | +1.01 / 13.6% / 751 |
| 2021 | +1.28 / 21.2% / 410 | +0.63 / 10.9% / 823 |
| 2022 | +1.14 / 22.5% / 413 | +0.98 / 12.4% / 752 |
| 2023 | +1.33 / 19.9% / 376 | +0.90 / 9.8% / 891 |
| 2024 | +1.02 / 20.7% / 386 | +1.37 / 13.1% / 803 |
| 2025 | +1.69 / 21.1% / 331 | +0.95 / 12.2% / 870 |
| 2026 | +1.07 / 23.0% / 226 | +1.24 / 13.5% / 591 |
| **2020-26** | +1.21 / 20.6% / 2548 | +1.00 / 12.1% / 5481 |

## The three readings

- **RB.** Walk-forward pick (2020-25, proposed for 2026 on): **0.5**; season by season 0.05, 0.5, 0.7, 0.7, 0.5, 0.5. Pooled optimum 2021-26: **0.5**, team-season bootstrap interval 0.05 to 0.7 (1000 resamples). Plateau centre: **0.275** (grid values within 1 SE of the best: 0.05 to 0.8, 20 of 25). Today's 0.4 is inside the interval and off the plateau.
- **REC.** Walk-forward pick (2020-25, proposed for 2026 on): **0.05** (the extended edge); season by season 0.05, 0.05, 0.05, 0.05, 0.05, 0.05. Pooled optimum 2021-26: **0.05** (the extended edge), team-season bootstrap interval 0.05 to 0.125 (1000 resamples). Plateau centre: **0.075** (grid values within 1 SE of the best: 0.05 to 0.125, 4 of 25). Today's 0.2 is outside the interval and off the plateau.

Today's value is the control and scores exactly 0 (asserted in the run).

## Every variant

Gain = net points per row against today's cut, paired on identical rows, SE clustered by team-game; for
nested_net_hit the gain is in hit rate.

| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Seasons z (2021..26) | Rows changed |
|---|---|---|---|---|---|---|---|---|
| nested_net_lift | RB | 0.05 0.5 0.7 0.7 0.5 0.5 | 0.5 | +0.2587 | 0.1297 | +1.99 | +2.6 -1.0 +1.0 -1.1 +1.0 +1.0 | 52 of 219 |
| nested_net_lift | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.3878 | 0.1231 | +3.15 | -0.0 +2.0 +1.9 +4.0 -0.1 -0.0 | 1714 of 2004 |
| nested_net_hit | RB | 0.125 0.125 0.7 0.2 0.2 0.2 | 0.2 | -0.0032 | 0.0104 | -0.31 | +0.3 -5.7 +1.6 +1.1 -2.5 -3.3 | 68 of 219 |
| nested_net_hit | REC | 0.05 0.05 0.275 0.05 0.45 0.45 | 0.45 | +0.0045 | 0.0052 | +0.85 | -0.2 +0.3 +1.9 +0.6 +1.9 -0.3 | 1080 of 2004 |
| absent_any_dnp | RB | 0.05 0.05 0.05 0.05 0.15 0.15 | 0.15 | +1.0562 | 0.1665 | +6.34 | +8.1 +5.1 +0.7 +1.6 +1.2 +1.4 | 378 of 498 |
| absent_any_dnp | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.4894 | 0.0925 | +5.29 | +1.0 +2.1 +2.9 +3.9 +1.4 +1.6 | 2815 of 3365 |
| fa_below_top3 | RB | 0.05 0.225 0.225 0.225 0.225 0.225 | 0.225 | +1.3911 | 0.4255 | +3.27 | +2.9 +1.7 -1.0 +0.0 +1.0 -1.0 | 16 of 54 |
| fa_below_top3 | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.3340 | 0.1024 | +3.26 | +0.6 +1.9 +2.2 +2.5 +0.7 +0.2 | 1672 of 1947 |
| surfaced_top1 | RB | 0.425 0.5 0.7 0.7 0.5 0.5 | 0.5 | -0.0230 | 0.0633 | -0.36 | +1.4 -1.0 +1.0 -1.1 +1.0 +1.0 | 12 of 174 |
| surfaced_top1 | REC | 0.05 0.05 0.075 0.075 0.05 0.05 | 0.05 (edge) | +0.4670 | 0.2299 | +2.03 | +0.1 +0.3 +1.5 +3.5 -0.2 +0.0 | 537 of 672 |
| first_game_only | RB | 0.225 0.425 0.45 0.45 0.45 0.45 | 0.45 | +0.0883 | 0.0594 | +1.49 | +0.0 +0.0 +1.2 +1.0 +0.0 +1.1 | 10 of 78 |
| first_game_only | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.5279 | 0.1647 | +3.20 | +0.4 +1.9 +1.6 +4.0 -0.9 +0.7 | 822 of 1058 |
| wr_te_split (WR) | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.3973 | 0.1505 | +2.64 | +0.3 +2.0 +1.6 +3.2 -0.6 -0.8 | 1188 of 1388 |
| wr_te_split (TE) | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.4080 | 0.2109 | +1.93 | -0.7 +0.7 +1.1 +2.4 +0.5 +1.0 | 526 of 616 |

- **today (control):** exactly 0 in every season, both groups.
- **nested_net_hit:** on "would start" the sign does not help. Surfaced receivers hit 10.3% at today's cut and
  13.9% at 0.05, against a no-sign baseline of 12.1% (WR) and 20.6% (TE). The hit objective's
  proposed cut is 0.45 for REC (no event reaches it: surface nobody) and 0.2 for RB; RB has seasons under z -2
  on it (2022, 2025, 2026).
- **pooled_optimum:** in the three readings above. On the hit objective (200 resamples): RB 0.475
  (interval 0.125 to 0.7), REC 0.45 (interval 0.075 to 0.45).
- **wr_te_split:** pooled optimum WR 0.075 (interval 0.05 to 0.125), TE 0.05
  (interval 0.05 to 0.375). Difference 0.025, SE 0.0795, z 0.31: under 2 SE,
  so one value for WR and TE.
- **absent_any_dnp, fa_below_top3, surfaced_top1, first_game_only:** the same direction for REC under every
  definition (the pick stays on the floor, pooled z +2.0 to +5.3). RB picks move with the definition (0.15, 0.225,
  0.5, 0.45), which is what a thin group looks like.

## Pick-right on close pairs

Our number on each surfaced player against each non-surfaced free-agent proxy at his position in the same
team-week (`pairwise.hit_rate`, close = 3 points), 2021-26.

| Group | Events | Pairs | Pick-right | Close pairs | Pick-right, close |
|---|---|---|---|---|---|
| RB | today's cut (0.4) | 0 | - | 0 | - |
| RB | the walk-forward pick (0.5) | 0 | - | 0 | - |
| RB | no absence of 0.10+ | 3 | 66.7% | 1 | 0.0% |
| REC | today's cut (0.2) | 214 | 76.2% | 107 | 69.6% |
| REC | the walk-forward pick (0.05) | 1585 | 74.2% | 700 | 64.3% |
| REC | no absence of 0.10+ | 6890 | 76.1% | 2497 | 62.9% |

RB has almost no pairs: few teams have a fourth candidate back who played. For REC our ordering is right on
close pairs about as often with the sign as without it; the higher rate at today's cut rests on 107 close pairs.

## Limits

- **Outcome rows are played rows only.** The walk-forward file has no number for a player who did not play, so
  a surfaced player who then sat is missing, from events and baseline alike.
- **2026 covers Weeks 2-12** (where the walk-forward numbers end).
- **The free-agent proxy is share rank, not real rosters.** A candidate is anyone below his team's top 2 by prior
  share. A second back who is on the wire in our league is not a candidate here; a deep-roster stash is.
- **Our number is own_model's walk-forward, not the served Blend.** The Blend's own handling of a teammate out
  could leave less lift on the table than this shows.
- The baseline is "no absent teammate of 0.10 or more", so events from 0.05 to 0.10 sit in the baseline too. Their
  net lift is close to zero partly for that reason.
- A known-out teammate is one whose matrix row says Out, Doubtful or a reserve status, or who has no row. Many
  reserve-list players have a clean row and do not count (the row builder's report); absent_any_dnp is the
  check on that. For REC it points the same way. For RB it does not leave the answer alone: see the review note
  at the end.
- The sum objective rewards volume: a lower cut that adds rows a little over the baseline wins on net points even
  if the page would then show a line on most team-weeks with any absence (2,004 rows against 290 in six seasons).
  Whether the page wants that many lines is a display call the numbers do not make.

## Wiring note (nothing wired)

No derived cut passed, so there is no `scripts/derived_keyshare.py`. If one is adopted later, the readers of
`spikes.KEY_SHARE` are `spikes.key_mates`, `spikes.key_doubts`, `with_without.TGT_KEY` / `CAR_KEY`, `good_stash`,
`go_for_it.KEY_SHARE` and `blend_model.TRIG_KEY_*`. The last is a Blend input pinned by a test: following it
would need a `FIELDS_VERSION` bump and a `blend-train` rebuild, which the owner approves.

## MATE_SHARE

`spikes.MATE_SHARE` (today RB 0.30 of carries, WR and TE 0.15 of targets) is the out teammate's share at which a candidate in Players to gamble on gets the "teammate out" sign (`spikes.triggers`' mates filter). Registered as `mate_share_cut` in the same commit as the first idea, before any row was built.

- **Unit:** every free-agent-proxy candidate row (below the team's top 2 of the group), any rank by our number; s is the largest known-out same-group teammate share.
- **Grid:** 0.05 to 0.4 step 0.025, extended up to 0.8. There is no extension down: the row pack holds no absence under 0.05, so a pick of 0.05 is an edge and never an answer.
- **Baseline:** the same candidates in team-week-groups with no known-out teammate of share 0.05 or more (the rows allow it: every absence in the pack is 0.05 or more, so these are the team-weeks with no known absence at all). The first idea's 0.10 bar would put this grid's 0.05 to 0.10 events inside their own baseline. The literal 0.10 reading is the diagnostic `baseline_s10`, registered before scoring.
- **Scoring:** as the first idea: nested walk-forward pick (2020 warm-up), paired against today's cut on identical rows (every candidate row of an event with a known-out share of 0.05 or more), SE clustered by team-game, `protocol.verdict` with `protocol.season_check`.

### Verdict

- **RB: thin, not derivable for this group: today's cut stands.** Today 0.3; walk-forward pick 0.375 (by season 0.05, 0.05, 0.35, 0.375, 0.375, 0.375). Pooled gain +0.255 net points a row (SE 0.165, z +1.54); season z +2.5, -0.1, +0.6, -0.8, +1.1, +0.4 (82 of 219 rows change). Rows that change: +1.00 (z +1.92, n 82). `protocol.verdict`: adopt True, path sound; seasons below z -2: none. Candidate rows 2020-26: 2615 in all, 273 in events, 172 at a share of 0.10 or more (thin: under 300).
- **REC: measured, stands: the pick is the extended grid's edge, which is never an answer.** Today 0.15; walk-forward pick 0.05 (edge) (by season 0.05, 0.05, 0.05, 0.05, 0.05, 0.05). Pooled gain +0.207 net points a row (SE 0.068, z +3.04); season z +1.0, +1.4, +1.5, +3.5, -0.0, -0.1 (2263 of 3350 rows change). Rows that change: +0.31 (z +3.06, n 2263). `protocol.verdict`: adopt True, path small win; seasons below z -2: none. Candidate rows 2020-26: 16598 in all, 3820 in events, 2361 at a share of 0.10 or more.

### What the numbers say

- **RB is thin and flat.** 172 candidate rows at a share of 0.10 or more in seven seasons (the bar is about 300)
  and 59 at today's cut in 2021-26. Every grid value is within 1 SE of the best (the plateau is the whole grid),
  the pooled optimum is the floor and the walk-forward pick moves from 0.05 to 0.375. The registered rule alone
  would pass on the sound path (z +1.54, worst season z -0.8), but nearly all of the gain is 2021, whose cut and
  baseline come from 2020 alone (the 2020 RB baseline is -1.47 against +0.7 to +1.4 in later seasons). As for
  KEY_SHARE, a thin group gets no value.
- **REC points below 0.15 but cannot say how far.** Every season's pick is 0.05, the row pack's floor, and an
  edge is never an answer. Per row, the net lift is +0.05 to +0.15 in the cells from 0.05 to 0.125 and +0.3 to
  +0.7 in the cells from 0.125 to 0.275 (cell table): the step in lift per row is at 0.125, one grid step under
  today's 0.15. The sum objective takes the lower cells because they are a little over the baseline and many
  (3,350 rows at 0.05 against 1,087 at 0.15 in six seasons).
- **The sign marks players who beat our number, not players who would start.** On the hit objective no cut
  gains for REC (z +0.40) and RB loses (z -1.13, with 2024 at z -7.3 on 24 rows). Candidates at today's REC cut
  start 8.6% of the time, about what the same players do with no teammate out (baseline table).
- **The baseline reading changes nothing.** With the first idea's 0.10 bar (`baseline_s10`) the picks are the
  same and the pooled z is +2.47 (REC) and +1.43 (RB).
- **Two baselines appear in the tables.** The lead tables net each season against its own nested baseline; the
  cell and cut tables use the pooled 2020-26 baseline. That is why RB at today's cut reads +0.64 net in the lead
  table and -0.12 in the cut table: the 2021 rows are netted against 2020's low baseline.
- **To make REC derivable:** rebuild the pack with absent shares under 0.05 (`rows.MIN_SHARE` to 0) and register
  a new primary on a grid from 0.0, for both cuts at once. A per-row objective with a minimum n would also answer
  the volume question the sum objective leaves open.
- **Nothing is wired.** No cut passed for either constant, so there is no `scripts/derived_keyshare.py`. The
  reader of `spikes.MATE_SHARE` is `spikes.triggers`' mates filter (the `mate_out` sign); `spikes.py` is unchanged.

### Lead tables (candidate player-weeks 2021-26)

hit = would start in a 12-team PPR lineup; lift = actual minus our number; net = lift minus the no-sign baseline. Seasons with under 30 rows on either side are merged.

### RB: candidates at today's cut (0.3) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021-26 (merged) | 0.05, 0.35, 0.375 | 59 | 6.8% | +0.49 | +0.64 | 113 | 8.0% | +0.43 | +1.06 |
| **2021-26** | walk-forward | 59 | 6.8% | +0.49 | +0.64 | 113 | 8.0% | +0.43 | +1.06 |

Rows per season (today / derived): 2021 14/49, 2022 12/45, 2023 10/6, 2024 7/5, 2025 5/3, 2026 11/5.

### REC: candidates at today's cut (0.15) and at the walk-forward cut

| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 0.05 | 154 | 9.1% | +0.97 | +0.03 | 619 | 10.0% | +1.11 | +0.17 |
| 2022 | 0.05 | 234 | 8.6% | +1.66 | +0.78 | 725 | 9.9% | +1.36 | +0.48 |
| 2023 | 0.05 | 116 | 8.6% | +2.06 | +1.16 | 463 | 9.3% | +1.47 | +0.57 |
| 2024 | 0.05 | 251 | 7.6% | +1.18 | +0.26 | 531 | 9.0% | +1.64 | +0.72 |
| 2025 | 0.05 | 192 | 6.2% | +1.06 | +0.12 | 616 | 7.3% | +0.98 | +0.03 |
| 2026 | 0.05 | 140 | 12.9% | +1.65 | +0.68 | 396 | 10.3% | +1.21 | +0.23 |
| **2021-26** | walk-forward | 1087 | 8.6% | +1.39 | +0.46 | 3350 | 9.3% | +1.28 | +0.36 |

Rows per season (today / derived): 2021 154/619, 2022 234/725, 2023 116/463, 2024 251/531, 2025 192/616, 2026 140/396.

### The three readings

- **RB.** Walk-forward pick **0.375**. Pooled optimum 2021-26 **0.05** (edge), team-season bootstrap interval 0.05 to 0.375 (1000 resamples). Plateau centre **0.325** (0.05 to 0.8, 23 of 23 grid values within 1 SE of the best). Today's 0.3 is inside the interval and on the plateau. On the hit objective the pooled optimum is 0.2 (interval 0.05 to 0.6, 200 resamples).
- **REC.** Walk-forward pick **0.05** (edge). Pooled optimum 2021-26 **0.05** (edge), team-season bootstrap interval 0.05 to 0.125 (1000 resamples). Plateau centre **0.075** (0.05 to 0.125, 4 of 23 grid values within 1 SE of the best). Today's 0.15 is outside the interval and off the plateau. On the hit objective the pooled optimum is 0.075 (interval 0.05 to 0.6, 200 resamples).

### Every variant

| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Seasons z (2021..26) | Rows changed |
|---|---|---|---|---|---|---|---|---|
| nested_net_lift | RB | 0.05 0.05 0.35 0.375 0.375 0.375 | 0.375 | +0.2546 | 0.1652 | +1.54 | +2.5 -0.1 +0.6 -0.8 +1.1 +0.4 | 82 of 219 |
| nested_net_lift | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.2072 | 0.0681 | +3.04 | +1.0 +1.4 +1.5 +3.5 -0.0 -0.1 | 2263 of 3350 |
| nested_net_hit | RB | 0.05 0.05 0.05 0.05 0.2 0.05 | 0.05 (edge) | -0.0136 | 0.0121 | -1.13 | +0.6 -2.1 -0.3 -7.3 -1.8 +0.8 | 149 of 219 |
| nested_net_hit | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.0017 | 0.0042 | +0.40 | +0.6 +0.8 -0.0 +0.8 -1.0 -0.1 | 2263 of 3350 |
| baseline_s10 | RB | 0.05 0.05 0.35 0.375 0.375 0.375 | 0.375 | +0.2361 | 0.1650 | +1.43 | +2.4 -0.2 +0.6 -0.8 +1.1 +0.4 | 82 of 219 |
| baseline_s10 | REC | 0.05 0.05 0.05 0.05 0.05 0.05 | 0.05 (edge) | +0.1677 | 0.0680 | +2.47 | +0.5 +1.1 +1.3 +3.4 -0.2 -0.2 | 2263 of 3350 |

`today` (the control) scores exactly 0 in every season for both groups (asserted in the run). `nested_net_hit` gains are in hit-rate points a row; the others in net fantasy points a row. `pooled_optimum` is the three-readings list above.

### RB: by share cell (2021-26; neighbours under 30 rows merged)

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 42 | 9.5% | +0.77 | +0.15 |
| 0.075-0.100 | 41 | 12.2% | +1.41 | +0.79 |
| 0.100-0.175 (merged) | 34 | 2.9% | -0.17 | -0.78 |
| 0.175-0.250 (merged) | 31 | 6.5% | +0.42 | -0.19 |
| 0.250-0.350 (merged) | 33 | 9.1% | +0.71 | +0.09 |
| 0.350+ (merged) | 38 | 7.9% | +0.34 | -0.28 |

### RB: every candidate at or above each cut (2021-26)

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 219 | 8.2% | +0.61 | -0.01 | -1.4 |
| 0.075 | 177 | 7.9% | +0.57 | -0.04 | -7.8 |
| 0.1 | 136 | 6.6% | +0.32 | -0.30 | -40.3 |
| 0.125 | 121 | 7.4% | +0.39 | -0.23 | -28.2 |
| 0.15 | 108 | 7.4% | +0.42 | -0.20 | -21.1 |
| 0.175 | 102 | 7.8% | +0.48 | -0.13 | -13.6 |
| 0.2 | 94 | 8.5% | +0.58 | -0.03 | -3.1 |
| 0.225 | 82 | 8.5% | +0.45 | -0.17 | -14.0 |
| 0.25 | 71 | 8.5% | +0.51 | -0.11 | -7.6 |
| 0.275 | 65 | 7.7% | +0.40 | -0.22 | -14.5 |
| 0.3 | 59 | 6.8% | +0.49 | -0.12 | -7.3 |
| 0.325 | 49 | 6.1% | +0.07 | -0.55 | -26.9 |
| 0.35 | 38 | 7.9% | +0.34 | -0.28 | -10.5 |
| 0.375 | 34 | 8.8% | +0.54 | -0.08 | -2.7 |
| 0.4 | 31 | 6.5% | +0.02 | -0.60 | -18.6 |
| 0.45 | 19 | under 30 rows | - | - | -1.6 |
| 0.5 | 12 | under 30 rows | - | - | +9.0 |
| 0.55 | 8 | under 30 rows | - | - | +7.2 |
| 0.6 | 5 | under 30 rows | - | - | +3.6 |

### RB: the no-sign baseline (no known-out teammate of share 0.05 or more)

| Seasons | RB: lift / hit / n |
|---|---|
| 2020 | -1.47 / 11.1% / 288 |
| 2021 | +0.85 / 8.5% / 377 |
| 2022 | +0.87 / 8.0% / 423 |
| 2023 | +0.92 / 7.2% / 359 |
| 2024 | +0.71 / 5.7% / 331 |
| 2025 | +0.91 / 6.7% / 372 |
| 2026 | +1.44 / 10.4% / 192 |
| **2020-26** | +0.62 / 8.0% / 2342 |

### REC: by share cell (2021-26; neighbours under 30 rows merged)

| Largest known-out share | n | hit | lift | net lift |
|---|---|---|---|---|
| 0.050-0.075 | 722 | 8.5% | +1.15 | +0.15 |
| 0.075-0.100 | 538 | 9.8% | +1.05 | +0.05 |
| 0.100-0.125 | 534 | 9.6% | +1.15 | +0.15 |
| 0.125-0.150 | 469 | 11.3% | +1.68 | +0.68 |
| 0.150-0.175 | 363 | 10.7% | +1.48 | +0.48 |
| 0.175-0.200 | 252 | 8.7% | +1.45 | +0.45 |
| 0.200-0.225 | 156 | 9.0% | +1.35 | +0.35 |
| 0.225-0.250 | 101 | 5.0% | +1.52 | +0.52 |
| 0.250-0.275 | 94 | 7.4% | +1.30 | +0.30 |
| 0.275-0.300 | 63 | 3.2% | +0.56 | -0.44 |
| 0.300+ (merged) | 58 | 6.9% | +1.43 | +0.43 |

### REC: every candidate at or above each cut (2021-26)

| Cut | n | hit | lift | net lift | U (net points) |
|---|---|---|---|---|---|
| 0.05 | 3350 | 9.3% | +1.28 | +0.28 | +953.8 |
| 0.075 | 2628 | 9.5% | +1.32 | +0.32 | +846.6 |
| 0.1 | 2090 | 9.4% | +1.39 | +0.39 | +821.0 |
| 0.125 | 1556 | 9.4% | +1.48 | +0.48 | +742.6 |
| 0.15 | 1087 | 8.6% | +1.39 | +0.39 | +423.2 |
| 0.175 | 724 | 7.5% | +1.34 | +0.34 | +247.3 |
| 0.2 | 472 | 6.8% | +1.28 | +0.28 | +133.1 |
| 0.225 | 316 | 5.7% | +1.25 | +0.25 | +78.3 |
| 0.25 | 215 | 6.0% | +1.12 | +0.12 | +25.5 |
| 0.275 | 121 | 5.0% | +0.98 | -0.02 | -2.7 |
| 0.3 | 58 | 6.9% | +1.43 | +0.43 | +25.0 |
| 0.325 | 30 | 6.7% | +1.61 | +0.61 | +18.3 |
| 0.35 | 15 | under 30 rows | - | - | -10.1 |
| 0.375 | 8 | under 30 rows | - | - | -8.4 |

### REC: the no-sign baseline (no known-out teammate of share 0.05 or more)

| Seasons | TE: lift / hit / n | WR: lift / hit / n |
|---|---|---|
| 2020 | +0.84 / 9.6% / 757 | +1.02 / 9.5% / 981 |
| 2021 | +0.97 / 11.1% / 812 | +0.72 / 7.8% / 1119 |
| 2022 | +0.94 / 11.3% / 813 | +0.95 / 8.8% / 940 |
| 2023 | +1.02 / 9.1% / 854 | +0.96 / 6.8% / 1241 |
| 2024 | +0.88 / 10.1% / 873 | +1.15 / 9.3% / 1099 |
| 2025 | +1.24 / 9.0% / 813 | +1.03 / 9.6% / 1125 |
| 2026 | +1.08 / 9.7% / 576 | +1.30 / 10.8% / 775 |
| **2020-26** | +0.99 / 10.0% / 5498 | +1.00 / 8.8% / 7280 |

## Close-out: both cuts

| Constant | Group | Today | Walk-forward pick | Pooled gain (net points a row) | z | Worst season z | Rows 0.10+ (2020-26) | Verdict |
|---|---|---|---|---|---|---|---|---|
| KEY_SHARE | RB | 0.4 | 0.5 | +0.259 | +1.99 | -1.1 | 171 | thin, not derivable for this group: today's cut stands |
| KEY_SHARE | REC | 0.2 | 0.05 (edge) | +0.388 | +3.15 | -0.1 | 1448 | measured, stands: the pick is the extended grid's edge, which is never an answer |
| MATE_SHARE | RB | 0.3 | 0.375 | +0.255 | +1.54 | -0.8 | 172 | thin, not derivable for this group: today's cut stands |
| MATE_SHARE | REC | 0.15 | 0.05 (edge) | +0.207 | +3.04 | -0.1 | 2361 | measured, stands: the pick is the extended grid's edge, which is never an answer |

Every variant registered in `reports/registry/key_share.jsonl` has a result line (15 registered: 10 for `key_share_cut`, 5 for `mate_share_cut`). Both controls score exactly 0. Today's four values stand.

## Review note (project manager, 24 Dec 2026)

Checked: the run reproduces `reports/research_key_share.json` and this report byte for byte from the frozen pack; 15 registrations and 15 results in the registry, one primary per idea; 29 tests pass with numpy hidden; `spikes.py` is unchanged and there is no switch module.

- **What `protocol.verdict` says, and what was decided.** All four primaries return adopt True with no season below z -2 (KEY RB sound, KEY REC small win, MATE RB sound, MATE REC small win). None is adopted, on two rulings that sit beside the verdict: an edge of the data is never the answer (both REC cuts; in the registration), and a thin group gets no value (both RB cuts; the registration names a group thin, the no-value consequence was the scorer's ruling, written in `score.py` before scoring). The owner may overrule the second.
- **The would-start test fails at every cut.** Surfaced receivers start 10.3% of the time at today's cut and 13.9% at 0.05; the same kind of player with no teammate out starts 12.1% (WR) and 20.6% (TE). The sign finds players who beat our number by about half a point, not starters. Pick-right on close pairs is 69.6% at today's cut (107 pairs), 64.3% at 0.05 (700) and 62.9% with no sign (2,497).
- **RB is thin partly because of the known-out rule.** Reserve-list players with a clean matrix row do not count as out (450 of 910 did-not-play absences of share 0.10 or more). Counting every did-not-play (`absent_any_dnp`) gives RB 393 surfaced rows at 0.10 or more, over the 300 bar, picks of 0.05 to 0.15 and a pooled gain of +1.056 a row (z +6.34, no season below +0.7). That reading is not point-in-time (gameday inactives are known 90 minutes before kickoff, healthy scratches not at all), so it is a diagnostic only, but it says today's RB 0.40 is more likely too high than right.
- **Next run (one registration for both constants):** count a reserve-list roster status as known out, rebuild the pack with absent shares from 0, grid from 0.0, and a per-row objective with a minimum n beside the sum.

