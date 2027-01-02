# DEF calibration: does our defence number read low?

Research only; nothing live changed. Registry: `reports/registry/def_calibration_20270102.jsonl` (idea
`def_calibration`, registered 2 Jan 2027 before any fix was scored). Numbers: `reports/research_def_calibration.json`,
made by `scripts/dev/defcalib/measure.py` (reruns from the cached control in about 1 second).

## 1. Where the bias is (task 1, 2 Jan 2027)

**Verdict: DEF does not read low.** (a) On the walk pooled: no, 50.1% of defences scored above our number
(z +0.22). (b) In 2026: no, 51.2% (z +0.39). (c) In 2026 Weeks 13+: no, 53.3% on 122 rows (z +0.43). (d) Only in
the ledger's live numbers: no, the published number is on average 0.10 points *above* the walk's, and the walk's own
number gives the same picture on the same rows (62.0% against the published 59.9%). The evidence that started this
is one week: Week 16 of 2026, when 75% of all 32 defences beat our number on the walk too. Of 96 cells looked at,
2 are beyond 2 SE (chance alone gives about 4), both single weeks of 2026 (Week 16 and Week 9), and none clears
the bar for 96 looks (z 3.47). No fix is scored or proposed here.

### The control: the DEF number as served on main today

own_model Base, inputs `model, opp_implied, wind, def_nq_late, elim_late`, mean + median shift (interp on
`CALIB_EDGES`), ridge 100 (`derived_calib`), `derived_kdef` on (`NQ_VET_STARTS` 1), `FIELDS_VERSION` 22, walked by
`own_model_eval.walk_window` on the wide window. 6,617 scored rows, 2013-26.

- Spot check, 5 rows against own_model's own fit and predict (pure Python, today's switches): largest difference
  2e-14 (PHI 2026 Wk 16, NE 2026 Wk 14, BAL 2024 Wk 10, DEN 2022 Wk 5, HOU 2021 Wk 3).
- The wide rows (2013-2020) store `def_nq_late` at 16 career starts; it was re-made at 1 for them with the K/DEF
  priors job's own code (12 rows flip). Today's rows already store it at 1 (0 of them differ when re-made).
- **2026 weeks present: 2 to 16.** Main's harness stops at Week 12 (`calibrate.LAST_WEEK`), but the row files for
  Weeks 13-16 are in the cache; they are loaded in this script's process only, with their fields made by
  `own_model.add_fields`. No shared cache was rewritten. Week 1 is never on the walk (no earlier game); Week 17 has
  no row file (24 of its 26 ledger rows were still to play when this ran).
- Against the pre-28-Dec control (`.cache/kdefpriors/control_DEF.npy`, 6,495 shared rows): 4,506 rows (69.4%)
  differ by 0.05+, mean difference -0.010; share above 49.9% before, 50.1% now; MAE 5.17 before, 5.16 now.

Saved for task 2: `.cache/defcalib/control_DEF_served.npy` and `control_DEF_served_keys.json` (season, week, team,
points scored), plus `def_rows.json.gz` (each row's inputs and stat line).

### Per season (points scored minus our number)

"Share above" counts ties half. z is against 50%, with the SE clustered by season-week (defences of one week move
together; it is the z led with here, and the plain binomial z differs by under 0.5 everywhere). Pick-right is the
control's own hit rate on close pairs (within 3.0), same week.

| Season | Rows | MAE | Pick-right, close pairs | Share above | z | Mean error | Median error |
|---|---|---|---|---|---|---|---|
| 2013 | 470 | 5.49 | 55.7% | 51.5% | +0.64 | +1.01 | +0.19 |
| 2014 | 479 | 5.58 | 54.9% | 50.1% | +0.06 | +1.02 | +0.00 |
| 2015 | 479 | 5.48 | 56.5% | 48.9% | -0.65 | +0.90 | -0.19 |
| 2016 | 477 | 5.09 | 57.2% | 48.2% | -0.83 | +0.89 | -0.22 |
| 2017 | 481 | 5.33 | 57.0% | 52.2% | +0.99 | +1.22 | +0.27 |
| 2018 | 452 | 5.28 | 56.5% | 48.2% | -0.89 | +0.99 | -0.12 |
| 2019 | 474 | 5.55 | 56.1% | 49.6% | -0.18 | +1.10 | -0.14 |
| 2020 | 467 | 4.93 | 55.3% | 51.8% | +0.68 | +1.16 | +0.19 |
| 2021 | 478 | 5.05 | 56.3% | 49.8% | -0.14 | +1.17 | -0.07 |
| 2022 | 478 | 4.69 | 55.4% | 52.5% | +1.09 | +0.98 | +0.27 |
| 2023 | 480 | 5.20 | 57.4% | 47.7% | -1.41 | +0.91 | -0.25 |
| 2024 | 479 | 4.79 | 57.8% | 50.3% | +0.16 | +0.91 | +0.04 |
| 2025 | 478 | 5.03 | 57.5% | 49.8% | -0.10 | +1.07 | -0.02 |
| 2026 | 445 | 4.60 | 56.2% | 51.2% | +0.39 | +1.05 | +0.31 |
| **2013-26, seasons equal** | 6,617 | 5.15 | | 50.1% | +0.22 | +1.03 | +0.02 |
| **2021-26, seasons equal** | 2,838 | 4.89 | | 50.2% | +0.25 | +1.02 | +0.05 |

The mean error of about +1.0 every season is by design: the number is a median and defence scores have a long
upper tail. The median error is within 0.31 of zero in every season.

### The cuts

Cells under 300 rows are thin. Every 2026 cell below the season level is thin.

| Cut | 2013-26: rows, share above, z | 2021-26 | 2026 |
|---|---|---|---|
| Weeks 1-6 | 2,112, 49.6%, -0.39 | 924, 49.4%, -0.44 | 153, 49.7%, -0.09 |
| Weeks 7-12 | 2,361, 48.9%, -1.14 | 1,029, 49.9%, -0.11 | 170, 51.2%, +0.22 |
| Weeks 13+ | 2,144, 52.0%, **+1.91** | 885, 51.5%, +0.86 | 122, 53.3%, +0.43 |
| Home | 3,329, 49.6%, -0.52 | 1,423, 50.4%, +0.33 | 224, 48.7%, -0.42 |
| Away | 3,288, 50.7%, +0.74 | 1,415, 50.0%, +0.03 | 221, 53.8%, +0.86 |
| Opp QB: expected starter | 6,509, 50.2%, +0.31 | 2,772, 50.2%, +0.21 | 418, 51.4%, +0.45 |
| Opp QB: new starter, late (`def_nq_late`) | 23, 56.5%, +0.63 | 15, 66.7%, +1.29 | 5, 80.0%, +1.34 |
| Opp QB: new starter, other (`def_nq`) | 85, 44.7%, -0.91 | 51, 47.1%, -0.37 | 22, 40.9%, -0.71 |
| Our number, lowest quarter (to 5.7) | 1,655, 51.4%, +1.06 | 896, 50.9%, +0.52 | 161, 55.3%, +1.13 |
| Our number, 2nd quarter | 1,654, 49.3%, -0.57 | 700, 49.0%, -0.60 | 79, 40.5%, -1.56 |
| Our number, 3rd quarter | 1,654, 50.1%, +0.05 | 731, 50.8%, +0.42 | 171, 51.5%, +0.36 |
| Our number, top quarter | 1,654, 49.8%, -0.19 | 511, 49.9%, -0.05 | 34, 55.9%, +0.89 |
| Expected points allowed under 17 | 429, 49.7%, -0.15 | 215, 50.7%, +0.23 | 30, 50.0%, 0.00 |
| 17-20 | 1,217, 52.0%, +1.41 | 561, 51.7%, +0.84 | 85, 54.1%, +0.63 |
| 20-23 | 1,852, 49.9%, -0.05 | 793, 51.3%, +0.89 | 125, 49.6%, -0.11 |
| 23-26 | 1,826, 48.6%, -1.17 | 756, 47.8%, -1.26 | 120, 54.2%, +0.69 |
| 26+ | 1,293, 50.9%, +0.59 | 513, 50.3%, +0.13 | 85, 47.1%, -0.53 |

- The opposing-QB cut uses the rows' own fields: `def_nq` (a new starter this week) and `def_nq_late` (new and a
  career backup or late pick, at today's 1 start). The rows carry no separate "backup" flag; `opp_qb` is only his id.
- The nearest thing to a pattern is **Weeks 13+ over all 14 seasons: 52.0%, z +1.91**, median error +0.21. By
  season it is above 50% in 9 of 14 and not beyond 2 SE in any (2022 +1.94, 2017 +1.76, 2016 +1.69; 2019 -1.88,
  2025 -0.78; 2026 +0.43). It is one of 96 cells and under 2 SE, so it is a lead for task 2's reading, not a finding.
- **2026 week by week** (28-32 rows each): eight weeks below 50%, seven above. Week 16: 75.0% (binomial z +2.83, mean
  error +3.27); Week 9: 73.3% (z +2.56). Week 13: 42.9%, Week 14: 36.7%, Week 15: 56.2%. One week is a single
  cluster, so these z values are binomial and overstate: the 32 defences of a week are not independent.

**By the points the defence actually allowed** (this conditions on the result, so it shows the spread, not a bias;
not counted among the 96 cells):

| Points allowed | Rows 2013-26 | Share above | Median error | 2026 rows, share, median error |
|---|---|---|---|---|
| 0 | 68 | 100.0% | +13.13 | 3, 100%, +13.52 |
| 1-6 | 234 | 99.1% | +9.28 | 16, 100%, +8.18 |
| 7-13 | 926 | 91.4% | +6.35 | 73, 93.2%, +4.48 |
| 14-20 | 1,650 | 64.8% | +1.67 | 101, 61.4%, +1.87 |
| 21-27 | 1,788 | 39.7% | -1.05 | 124, 41.1%, -1.02 |
| 28-34 | 1,186 | 24.7% | -3.30 | 73, 26.0%, -2.91 |
| 35+ | 765 | 12.9% | -5.85 | 55, 16.4%, -4.64 |

2026 looks like every other season here. The line itself was not off in 2026: defences allowed 22.68 points against
22.40 implied (+0.28, SE 0.41); 2025 was +0.93 and 2024 +0.65.

**Components.** The rows carry no expectation for sacks, interceptions, fumbles or touchdowns, only for points
allowed (`opp_implied`, above), so these are the levels scored, per defence-game on the league's settings, from
Sleeper's stat lines (cached from 2020 only; every line adds up to the row's points). 2013-2019: not available.

| Season | Total | Sacks | INT | Fumbles | TDs | Points allowed | Sacks a game | INT a game | TDs a game |
|---|---|---|---|---|---|---|---|---|---|
| 2020 | 7.28 | 2.24 | 1.57 | 1.88 | 0.84 | 0.43 | 2.24 | 0.79 | 0.139 |
| 2021 | 7.74 | 2.27 | 1.68 | 1.70 | 0.83 | 1.05 | 2.27 | 0.84 | 0.138 |
| 2022 | 8.03 | 2.40 | 1.51 | 1.72 | 0.80 | 1.27 | 2.40 | 0.76 | 0.134 |
| 2023 | 8.49 | 2.59 | 1.58 | 1.83 | 0.84 | 1.38 | 2.59 | 0.79 | 0.140 |
| 2024 | 7.67 | 2.45 | 1.44 | 1.74 | 0.70 | 1.02 | 2.45 | 0.72 | 0.117 |
| 2025 | 7.36 | 2.37 | 1.44 | 1.53 | 0.83 | 0.85 | 2.37 | 0.72 | 0.138 |
| 2026 | 7.42 | 2.43 | 1.52 | 1.73 | 0.46 | 1.05 | 2.43 | 0.76 | 0.076 |

(Safeties 0.03-0.09 and blocked kicks 0.16-0.27 points a game, flat.) The one thing that moved in 2026 is
**touchdowns: 0.076 a game against 0.117-0.140**, about 0.35 points a game fewer. That lowers scores, so it cannot
make our number read low; it is why 2026's median error is only +0.31 while sacks, interceptions and fumbles ran at
or above 2025.

### The ledger's live 2026 numbers

Ledger `4a552b42` (fetched 2 Jan 2027) holds Weeks 12-17. Its DEF rows are few before Week 15 because the league-wide
rows started in Week 14. Graded on the cached Sleeper stat lines, as the nerd report does.

| Week | Rows | Share above | z | Mean error | MAE | Published by |
|---|---|---|---|---|---|---|
| 12 | 3 | 33.3% | -0.58 | -0.67 | 5.47 | matrix 1 (before 26 Nov 13:59 SAST), own_model 2 |
| 13 | 1 | 100% | +1.00 | +3.20 | 3.20 | own_model |
| 14 | 11 | 45.5% | -0.30 | +0.62 | 6.07 | own_model |
| 15 | 25 | 54.0% | +0.40 | +1.64 | 4.85 | own_model |
| 16 | 31 | **71.0%** | **+2.33** | +2.99 | 4.84 | own_model |
| 17 | 2 (24 still to play) | 0.0% | -1.41 | -2.90 | 2.90 | own_model |
| **To Week 16** | 71 | **59.9%** | **+1.66** | +2.00 | 5.04 | |
| With Week 17 so far | 73 | 58.2% | +1.40 | +1.86 | 4.98 | |

The nerd report's 71% (z +2.3) and 60% (z +1.7) are confirmed: 31 and 71 rows. 31 of the 71 rows are Week 16.
Without Week 16 the ledger reads 51.3% on 40 rows.

**Registered diagnostic `live_walk_gap`** (recorded in the registry): 71 ledger rows are also on the walk, with the
same points scored on all 71.

| | |
|---|---|
| Published minus the walk's number | mean **+0.10**, median +0.04 (the live number is the higher one) |
| Rows differing by 0.25+ / 1.0+ | 39% / 6% |
| Share above on the published number | 59.9% (z +1.66) |
| Share above on the walk's number, same rows | 62.0% (z +2.02) |
| Week 16 alone | published 71.0%, walk 74.2%, mean gap +0.10 |

So there is no live-only bias: the live path and the walk agree, and both had a high Week 16. Where single rows
differ, the inputs say why (ledger input minus the walk's row, 69 rows with a factor table):

- **Wind** differs on 74% of rows (mean absolute 3.1 mph): the live build reads the forecast, the row the cached value.
- **The line** (`opp_implied`) and the **matrix number** differ on 27% of rows, by 0.12 and 0.07 points on average:
  the build time against the row's line.
- **`def_nq_late`** differs on 2 rows (HOU Weeks 15 and 16: live 1, walk 0), and those and CAR Week 16 (published
  8.8, walk 11.2, same inputs bar wind) are the largest gaps. These numbers were published on 20-27 Dec under the
  constants of that day; the walk uses the constants switched on 27-28 Dec (`NQ_VET_STARTS` 16 to 1, DEF ridge 1 to
  100), which re-define that flag and its weight.
- `elim_late` is missing from the factor table of 13 early rows (published before it was an input).

None of these is a level shift.

### What this means for task 2

The registered primary (`season_drift_shift`) is still scored once as registered. Going in: the control's share
above is within 2 SE of 50% pooled, in every season and in 2026 Weeks 13+, so the report's lead will be "DEF does
not read low". The only leads are late-season weeks over all seasons (52.0%, z +1.91, one of 96 cells) and 2026's
missing defensive touchdowns, which points the other way.
